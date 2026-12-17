// #39. Mol* 5.13.1 discards even a completed read after five unsuccessful
// polls. For an unchanged screen pick, bound an unsignalled fence by elapsed
// time instead. Keep zero-timeout polling and immediate WAIT_FAILED handling.
export const pickFence = {
  target: "lib/mol-canvas3d/passes/pick.js",
  edits: [
    ["    check() {", "    check(currentScreenPick = false) {"],
    ["        this.fenceTimestamp = now();", "        this.lag = 0;\n        this.fenceTimestamp = now();"],
    ["        if (res === gl.WAIT_FAILED || this.lag >= this.maxAsyncReadLag) {",
     `        const expired = currentScreenPick
            ? res === gl.TIMEOUT_EXPIRED && now() - this.fenceTimestamp >= 1000
            : this.lag >= this.maxAsyncReadLag;
        if (res === gl.WAIT_FAILED || expired) {`],
  ],
};
