"""Collection-owned reuse of static AnyWidget topology, before stream allocation."""

from __future__ import annotations

import json
from collections import OrderedDict
from dataclasses import dataclass
from threading import RLock
from weakref import ref

# Two copies of the largest measured v1 inventory fit. The entry bound
# also limits the bookkeeping cost of a collection with many tiny systems.
_MAX_BYTES = 64 * 1024 * 1024
_MAX_ENTRIES = 4


@dataclass(frozen=True)
class _Source:
    """Compare providers by identity, without retaining them or trusting recycled IDs."""

    revision: int
    system: ref
    topology: ref
    chemistry: ref | None
    state: int | None
    reference: int | None
    count: int

    @classmethod
    def capture(cls, view, message):
        system = view.molsys
        states = system.chemical_states
        try:
            providers = ref(system), ref(system.topology), ref(states) if states is not None else None
        except TypeError:
            return None
        return cls(
            message.molecular_revision,
            *providers,
            view._chemical_state,
            states.reference_chemical_state_index if states is not None else None,
            states.n_chemical_states if states is not None else 0,
        )

    def matches(self, view):
        system = view.molsys
        if system is None or self.revision != view._molecular_projection_revision or self.system() is not system:
            return False
        if self.topology() is not system.topology or self.state != view._chemical_state:
            return False
        states = system.chemical_states
        if states is None or self.chemistry is None:
            return states is None and self.chemistry is None
        return (
            self.chemistry() is states
            and self.reference == states.reference_chemical_state_index
            and self.count == states.n_chemical_states
        )


@dataclass(frozen=True)
class _Entry:
    source: _Source
    metadata: bytes
    buffers: tuple[bytes, ...]

    @property
    def size(self):
        return len(self.metadata) + sum(map(len, self.buffers))

    def unpack(self):
        # Connector-owned lists and memoryview handles may be mutated or
        # released. Only immutable bytes survive to the next delivery.
        return json.loads(self.metadata), tuple(memoryview(buffer) for buffer in self.buffers)


class _TopologyCache:
    """Byte- and entry-bounded LRU. No coordinates, View or renderer is owned here."""

    def __init__(self, *, max_bytes=_MAX_BYTES, max_entries=_MAX_ENTRIES):
        if any(type(bound) is not int or bound <= 0 for bound in (max_bytes, max_entries)):
            raise ValueError("Topology cache limits must be positive integers.")
        self._entries = OrderedDict()
        self._max_bytes = max_bytes
        self._max_entries = max_entries
        self._lock = RLock()
        self._bytes = 0
        self._hits = self._misses = self._evictions = self._oversized = 0

    def info(self):
        with self._lock:
            return dict(
                entries=len(self._entries),
                bytes=self._bytes,
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                oversized=self._oversized,
            )

    def clear(self):
        with self._lock:
            self._entries.clear()
            self._bytes = 0

    def discard(self, view_id):
        with self._lock:
            for key in tuple(self._entries):
                if key[0] == view_id:
                    self._bytes -= self._entries.pop(key).size

    def request(self, view, message, limit):
        source = _Source.capture(view, message)
        if source is None:
            # A provider without weak references can still be serialized normally.
            self.discard(view.id)
            return None
        # A typed header is valid only within the negotiated per-buffer
        # limit. Relayed canvases continue to negotiate the v1 variant.
        return _Request(self, view, message, (view.id, limit), source)

    def _lookup(self, request):
        with self._lock:
            if not request.current():
                return None
            if any(
                key[0] == request.view.id and not entry.source.matches(request.view)
                for key, entry in self._entries.items()
            ):
                self.discard(request.view.id)
            entry = self._entries.get(request.key)
            if entry is None:
                self._misses += 1
                return None
            self._hits += 1
            self._entries.move_to_end(request.key)
        return entry.unpack()

    def _store(self, request, static, buffers):
        # An unsupported typed projection took the ordinary fallback.
        # Never bind that fallback to a successful typed negotiation.
        if request.key[1] is not None and "topology" not in static:
            return
        binary_size = sum(buffer.nbytes for buffer in buffers)
        metadata = None
        # Every v1 atom column needs at least one byte per value, even
        # before separators. Skip the JSON copy for obvious oversize data.
        minimum = binary_size + sum(len(column) for column in static.get("atoms", {}).values())
        if minimum <= self._max_bytes and request.current():
            metadata = json.dumps(static, separators=(",", ":"), allow_nan=False).encode()
        with self._lock:
            if not request.current():
                return
            if metadata is None or binary_size + len(metadata) > self._max_bytes:
                self._oversized += 1
                return
            previous = self._entries.pop(request.key, None)
            if previous is not None:
                self._bytes -= previous.size
            entry = _Entry(request.source, metadata, tuple(bytes(buffer) for buffer in buffers))
            while self._entries and (
                len(self._entries) >= self._max_entries or self._bytes + entry.size > self._max_bytes
            ):
                self._bytes -= self._entries.popitem(last=False)[1].size
                self._evictions += 1
            self._entries[request.key] = entry
            self._bytes += entry.size


@dataclass(frozen=True)
class _Request:
    """Ephemeral generation check. Only the weak source goes into the LRU."""

    cache: _TopologyCache
    view: object
    message: object
    key: tuple[str, int | None]
    source: _Source

    def current(self):
        owner = self.view.viewer
        return (
            owner is not None
            and not owner.closed
            and owner._topology_cache is self.cache
            and not self.view.closed
            and self.message is self.view._current_molecular_projection
            and self.source.matches(self.view)
        )

    def lookup(self):
        return self.cache._lookup(self)

    def store(self, static, buffers):
        self.cache._store(self, static, buffers)
