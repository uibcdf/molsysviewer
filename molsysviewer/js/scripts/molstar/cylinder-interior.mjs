/*
The MIT License

    Copyright (c) 2017 - now, Mol* contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
*/
// MolI/molsysviewer#39. Backport Mol* 30d4104df (MIT) to the 5.13.1
// depth convention. Keep the cap fallback when the body fails the near test.
const cap = `    #ifdef dSolidInterior
        if (depthBack) {
            if (!solidInteriorBackCap(entryPosition, cameraNormal, modelPosition, viewPosition, fragmentDepth)) return false;
        } else if (!solidInteriorCap(rayOrigin, rayDir, frontT, t, frontDepth, objectClipped, frontModelPosition, cameraNormal, modelPosition, viewPosition, fragmentDepth)) return false;
    #endif
    return true;`;

function indent(text, spaces) {
  return text.replace(/^(?=.)/gm, " ".repeat(spaces));
}

function hit(normal, shared) {
  const finish = shared ? "inside = fragmentDepth > 0.0;" : `if (fragmentDepth > 0.0) {
${cap}
}`;
  return `interior = true;
cameraNormal = ${normal};
modelPosition = rayOrigin + t * rayDir;
viewPosition = (uView * vec4(modelPosition, 1.0)).xyz;
fragmentDepth = calcDepth(viewPosition);
${finish}`;
}

function interior(shared) {
  const ends = `if (topCap && y < 0.0) {
    // top cap
    t = -baoc / bard;
    if (abs(k1 + k2 * t) < -h) {
${indent(hit("ba / baba", shared), 8)}
    }
} else if (bottomCap && y >= 0.0) {
    // bottom cap
    t = (baba - baoc) / bard;
    if (abs(k1 + k2 * t) < -h) {
${indent(hit("-ba / baba", shared), 8)}
    }
}`;
  const finish = shared ? `if (!inside) {
${indent(ends, 4)}
}

// one call site of each: the compilers inline them with their clip loops, per site
if (inside) {
${cap}
}` : ends;
  return `        // body inside
        h = -h;
        t = (-k1 - h) / k2;
        y = baoc + t * bard;
${shared ? "        bool inside = false;\n" : ""}        if (y > 0.0 && y < baba) {
${indent(hit("-(oc + t * rayDir - ba * y / baba) / radius", shared), 12)}
        }

${indent(finish, 8)}`;
}

export const cylinderInterior = {
  target: "lib/mol-gl/shader/cylinders.frag.js",
  edits: [[interior(false), interior(true)]],
};
