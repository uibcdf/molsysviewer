import type { ImageIllumination, IlluminationRecord } from "../plugin/image-illumination";

const prefix = "data:image/png;base64,";
const headerLength = prefix.length + 44; // Signature and complete IHDR occupy 33 bytes.

export function isPngDataUri(value: unknown): value is string {
    return typeof value === "string" && value.startsWith(prefix + "iVBORw0KGgo");
}

/** CRC-32 covers the four-byte PNG chunk type and its data. */
function crc32(bytes: Uint8Array): number {
    let crc = 0xffffffff;
    for (const byte of bytes) {
        crc ^= byte;
        for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
    }
    return (crc ^ 0xffffffff) >>> 0;
}

/** Match the Python receipt without decoding or re-encoding the image samples. */
export function studioPng(uri: string, requested?: ImageIllumination, actual?: IlluminationRecord): string {
    if (!isPngDataUri(uri)) throw new Error("PNG rendering returned no valid image.");
    if (requested === undefined) {
        if (actual !== undefined) throw new Error("Unexpected illumination on an ordinary PNG.");
        return uri;
    }
    if (actual?.mode !== requested.mode || actual.iterations !== requested.iterations
        || actual.denoise !== requested.denoise || actual.schedule !== "ssgi-ramp-v1"
        || !Number.isInteger(actual.sample_level) || actual.sample_level < 0 || actual.sample_level > 5
        || Object.keys(actual).length !== 5) {
        throw new Error("The originating canvas did not confirm the requested SSGI lighting.");
    }
    const header = uri.slice(0, headerLength);
    if (header.length !== headerLength || !atob(header.slice(prefix.length)).startsWith("\x89PNG\r\n\x1a\n\0\0\0\rIHDR")) {
        throw new Error("Invalid canvas PNG header.");
    }
    const body = new TextEncoder().encode("MolSysViewer illumination\0\0\0\0\0" + JSON.stringify({ requested, actual }));
    // Trailing JSON whitespace aligns the chunk to a Base64 boundary. The
    // existing compressed pixels and all remaining chunks stay byte-identical.
    const size = body.length + (3 - body.length % 3) % 3;
    const bytes = new Uint8Array(12 + size);
    const view = new DataView(bytes.buffer);
    view.setUint32(0, size);
    bytes.set([105, 84, 88, 116], 4); // uncompressed iTXt
    bytes.set(body, 8);
    bytes.fill(32, 8 + body.length, 8 + size);
    view.setUint32(8 + size, crc32(bytes.subarray(4, 8 + size)));
    return header + btoa(String.fromCharCode(...bytes)) + uri.slice(headerLength);
}
