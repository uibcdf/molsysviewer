---
summary: Qt startup reports an invalid D-Bus system address in Conda prefixes containing @.
issue: uibcdf/molsysviewer#278
status: open
opened: 2026-10-29
closed:
severity: low
verification: reproduced
area: [standalone, environment, diagnostics]
guard:
normative:
blocked_by: []
supersedes: []
---

# Invalid D-Bus system address in a relocated Conda prefix

**Consumer disposition, December 14, 2026.** Use the
[single-launch setting](../../docs/content/developer/standalone_surfaces.md#checking-a-d-bus-address-error-on-linux)
only on affected Linux hosts. MolSysViewer leaves the system and session
addresses under the caller's control. [Forgejo #30](https://git.uibcdf.org/MolI/molsysviewer/issues/30)
tracks the provider follow-up below.

## What

The maintainer reports these diagnostics on every `molsysviewer-qt 1TCD --demo`
launch, while the visible window renders and appears to function adequately:

```text
GBM is not supported with the current configuration. Fallback to Vulkan rendering in Chromium.
Failed to connect to the bus: In D-Bus address, character '@' should have been escaped
```

The D-Bus message is a reproducible connection failure. The GBM message is a
separate renderer-selection diagnostic; this report does not establish a GPU
failure, performance loss or a broken molecular workflow.

## How

Linux GNOME/Wayland, canonical Qt/PySide6 6.11.2, conda-forge `dbus` 1.16.2
`he8c428d_2`, environment `molsyssuite@uibcdf_3.14`. The installed
`lib/libdbus-1.so.3.38.3` contains this default address (parent path abbreviated):

```text
unix:path=<env-parent>/molsyssuite@uibcdf_3.14/var/run/dbus/system_bus_socket
```

`DBUS_SYSTEM_BUS_ADDRESS` is unset. The session address points to the existing
`/run/user/<uid>/bus` socket and has no `@`. The default system address contains
an unescaped `@`, which the [D-Bus address grammar](https://dbus.freedesktop.org/doc/dbus-specification.html#addresses)
rejects; its prefix-local socket also differs from the host socket.

An isolated ctypes probe loads that exact library, declares the `DBusError`
structure and public `dbus_error_init`, `dbus_bus_get`, `dbus_connection_unref`
and `dbus_error_free` signatures, and requests session (0) and system (1)
connections in fresh child processes. Outside the sandbox, the results are:

| Child environment | Session | System |
| --- | --- | --- |
| System override unset | connected | invalid-address error naming `@` |
| `DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket` | connected | connected |

The October probe lived in disposable pytest scratch. The reproducer below
uses the installed D-Bus command directly. A sandbox that blocks bus sockets
cannot establish whether the native connection succeeds.

For a process-local application check on this host, use:

```bash
DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket molsysviewer-qt 1TCD --demo
```

The isolated library check passes with this address. On 2026-10-29 the
maintainer also confirms that this exact application command removes the
D-Bus error, while the separate Vulkan message remains. This is a verified
process-local workaround on the observed host, not a provider/package fix.
The issue retains low severity; this environment-specific diagnostic does not
block 1.0, and no automatic environment rewrite is introduced.

## Why

A library/package fallback makes a functioning application emit a persistent
error and prevents that system-bus connection. The provider/package owns the
relocated default. MolSysViewer owns its consumer diagnosis and any justified launcher
integration. Related #109 tracks canonical Qt adoption, a separate boundary.

## What was refuted

- The error reproduces without MolSysViewer or Qt, so it is not caused by the new
  native header or the molecular rendering logic.
- The native session bus connects successfully. This is not evidence that the
  entire desktop D-Bus session is unavailable.
- Vulkan fallback does not imply CPU rendering. Qt documents its NVIDIA route
  in [Qt WebEngine Features](https://doc.qt.io/qt-6.10/qtwebengine-features.html#nvidia-on-linux).
- Disabling graphics acceleration, globally suppressing stderr or renaming the
  development environment is not required to isolate the address defect.

## Ixtlilton check on December 14

On Linux x86_64, Python 3.14.10 in `MolI_dev@3.14` used the same
`dbus` build as October. Both `dbus-send` and Qt WebEngine linked to
the prefix's `libdbus-1.so.3`. Its embedded system address contained
`MolI_dev@3.14/var/run/dbus/system_bus_socket`. The host socket existed.
Each check ran in a fresh process with the session address preserved.

| Observation | Default system address | Explicit host socket for this process |
| --- | --- | --- |
| System bus, `dbus-send` | Unescaped `@`, exit 1 | `boolean true`, exit 0 |
| QtDBus 6.11.2, system | `org.freedesktop.DBus.Error.BadAddress` | Connected, bus name registered |
| QtDBus 6.11.2, session | Connected, bus name registered | Connected, bus name registered |
| WebEngine 6.11.2, offscreen local page | Title read, one address error | Title read, zero address errors |
| MolSysViewer Qt transport and two payload generations | 2/2 passed | 2/2 passed |

The host rejected `org.freedesktop.DBus.Peer.Ping` after connection.
The reproducer uses the bus's own `NameHasOwner` read instead. The page
probe used the default Chromium sandbox. OpenGL and Vulkan initialization
failed in both offscreen runs and both reported software rendering. These
results isolate the bus warning. [Visible GPU review](../standalone_supported_environment.md#ixtlilton-visible-window-review)
remains pending.

The application source was [`00285e82`](https://git.uibcdf.org/MolI/molsysviewer/commit/00285e827a66335dbdf44bd5aa8b767de8e956e0).
The [resource-discovery and transport checks](../../tests/test_standalone.py)
guard the consumer contract. `test_qt_resource_discovery_preserves_bus_addresses`
exercises ordinary and `@` prefixes, an unset system address, the documented
socket and a custom address. `test_qt_event_transport_smoke_real_qt` checks the
inherited addresses across import and actual WebEngine startup in a child.
The launcher has no automatic socket selection. A prefix alone cannot
identify the caller's intended system bus.

To repeat the two native checks, use the following selection in the
development environment. On this host we ran it once with the system
address unset and once with the documented address set for the command.

```bash
python -m pytest --receptor=llm -m qt_runtime \
  tests/test_standalone.py::test_qt_event_transport_smoke_real_qt \
  tests/test_standalone.py::test_qt_payload_refs_replace_across_two_real_generations
```

The 51 selected core checks for standalone, Qt test selection and public
API documentation passed. The Sphinx HTML build passed with warnings
treated as errors. The rendered diagnostic and the report below both
reproduced the address error. The explicit-socket control passed.

## Provider review on December 14, 2026

**Reported in [conda-forge/dbus-feedstock #34](https://github.com/conda-forge/dbus-feedstock/issues/34).**
The published title and body match the approved report below. The package relocates the compiled
system bus address into the environment. An unescaped `@` causes a parse
failure. Even an escaped address targets a missing socket on Ixtlilton.
Await the maintainers' clarification of the intended Linux system bus
before considering a recipe change. No pull request was submitted.

### Related reports

The pre-filing [feedstock](https://github.com/conda-forge/dbus-feedstock) search covered
all seven issues and 26 pull requests, numbers 1 through 33, with 100
conversation comments and the additional review entries. No matching report
was found there. [PR 5](https://github.com/conda-forge/dbus-feedstock/pull/5)
concerns machine IDs. [Issue 15](https://github.com/conda-forge/dbus-feedstock/issues/15)
concerns a package installation error.

The public D-Bus GitLab inventory returned 583 issues and 612 merge
requests. The search covered titles and descriptions. Requests for notes
on the related issues returned HTTP 401. [D-Bus #405](https://gitlab.freedesktop.org/dbus/dbus/-/issues/405)
and [!329](https://gitlab.freedesktop.org/dbus/dbus/-/merge_requests/329)
cover escaping a socket path when constructing a transport. Our failure
occurs earlier, while parsing the compiled default. [D-Bus #217](https://gitlab.freedesktop.org/dbus/dbus/-/issues/217)
discusses the system socket location. [Omarchy #19331](https://github.com/omacom/omarchy/issues/19331)
and [Spyder #25377](https://github.com/spyder-ide/spyder/issues/25377)
also report a missing socket under a Conda prefix without `@`.

### Package and source comparison

The [feedstock recipe](https://github.com/conda-forge/dbus-feedstock/blob/269c830893ce8727bd905534837c168494f13a4f/recipe/recipe.yaml)
uses 1.16.2 build 2. The conda-forge linux-64 package index returned
`dbus-1.16.2-he8c428d_2.conda` with SHA-256
`87a0a42d4ccc527597eff3234509dfb03e0d9bf67d5e2b6fc758e2ef389d8abe`,
matching the installed package record. The package contains a 255-byte
prefix placeholder. Replacing it with the installation prefix and padding
binary strings with null bytes reproduced the installed `libdbus-1.so.3.38.3`,
`dbus-1.pc` and `system.conf` byte for byte. All three contain the same
unescaped address. The `dbus-send` executable was unchanged.

The [1.16.4](https://github.com/conda-forge/dbus-feedstock/pull/32/files)
and [1.16.6](https://github.com/conda-forge/dbus-feedstock/pull/33/files)
feedstock proposals were open. Their recipe changes update version,
checksum and build number. We verified the [source archives](https://dbus.freedesktop.org/releases/dbus/)
against all three recipe checksums. Across 1.16.2, 1.16.4, 1.16.6 and
[main at 02ed952e](https://gitlab.freedesktop.org/dbus/dbus/-/tree/02ed952ed07d1264a94fc4e4a6e7d6186b51ab8b),
the following inputs were byte-identical.

| Input | SHA-256 |
| --- | --- |
| [Meson](https://gitlab.freedesktop.org/dbus/dbus/-/blob/dbus-1.16.6/meson.build#L945-1021) from the `runtime_dir` assignment through the quoted system address, excluding the final newline | `608874f9714f7e968763a227dfb59452d363ed255b3721b56194a6ba60670b16` |
| `dbus/dbus-bus.c` | `af707c8254f4918e26ff3530c013ea534b33bfacd9aa3d28d6a63d718ae1e1b4` |
| `dbus/dbus-address.c` | `2eae928d38e2b45b4182b986fc8cd9ccda20c62223b21947e8431950a167229a` |

This is source evidence for the two newer releases. Runtime checks used
1.16.2. Repeat them on a new conda-forge package when available.

### Seven Linux controls

Each row ran the read-only query below in a fresh process. The alternate
prefix was a string supplied to `DBUS_SYSTEM_BUS_ADDRESS`. No second
environment was installed. The two host paths resolved to the same socket.

| Client | System address | Result |
| --- | --- | --- |
| conda-forge 1.16.2 | Default, variable unset | Invalid `@`, exit 1 |
| Same | Explicit copy of the prefix address | Invalid `@`, exit 1 |
| Same | Only `@` replaced with `%40` | Missing socket, exit 1 |
| Same | Only `@` replaced with `_` | Missing socket, exit 1 |
| Same | `unix:path=/run/dbus/system_bus_socket` | True, exit 0 |
| Same | `unix:path=/var/run/dbus/system_bus_socket` | True, exit 0 |
| Ubuntu 1.16.2-2ubuntu4.1 | Default, variable unset | True, exit 0 |

The [D-Bus specification](https://dbus.freedesktop.org/doc/dbus-specification.html#message-bus-types-system)
describes the well-known host address. Meson's `system_socket` option
also supplies the [daemon listener](https://gitlab.freedesktop.org/dbus/dbus/-/blob/dbus-1.16.6/bus/system.conf.in#L42).
A recipe change needs agreement on that behavior. Test relocated clients
with ordinary and `@` prefixes, preserve explicit addresses and verify the
intended listener without starting a second host system bus.

### Published report to conda-forge/dbus-feedstock

**Linux system bus address points inside the Conda environment and fails to parse with `@`**

With conda-forge `dbus 1.16.2 he8c428d_2` on linux-64, an environment
whose path contains `@` has an embedded default of the form
`unix:path=<prefix-with-@>/var/run/dbus/system_bus_socket`. In an
activated environment with that build, run the following in Bash.

```bash
(
  unset DBUS_SYSTEM_BUS_ADDRESS
  "$CONDA_PREFIX/bin/dbus-send" --system --print-reply=literal --reply-timeout=2000 \
    --dest=org.freedesktop.DBus /org/freedesktop/DBus \
    org.freedesktop.DBus.NameHasOwner string:org.freedesktop.DBus
)
```

The command exits 1 with `In D-Bus address, character '@' should have been escaped`.
On a machine with a working system bus at `/run/dbus/system_bus_socket`,
replacing the unset line inside the subshell with
`export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket`
returns `boolean true` and exits 0. Escaping just `@` as `%40` in the
original address changes the result to a missing socket. The session bus
works throughout.

Should Linux clients use the host system bus by default, or is the
prefix-local bus intentional? Both the client library and the daemon
configuration use the relocated address. We would like to confirm the
intended behavior before proposing a recipe change.

This issue report was prepared with assistance from GPT-6.3-Astra.
