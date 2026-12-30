import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { componentCache } from "./molstar/component-cache.mjs";
import { clipState } from "./molstar/clip-state.mjs";
import { sectionProgress } from "./molstar/section-progress.mjs";
import { cylinderNear } from "./molstar/cylinder-near.mjs";
import { cylinderInterior } from "./molstar/cylinder-interior.mjs";
import { depthLevels } from "./molstar/depth-levels.mjs";
import { markingPreparation } from "./molstar/marking-preparation.mjs";
import { markingDepth } from "./molstar/marking-depth.mjs";
import { pickingReadiness } from "./molstar/picking-readiness.mjs";
import { pickFence } from "./molstar/pick-fence.mjs";
import { pickLinking } from "./molstar/pick-linking.mjs";
import { hoverTarget } from "./molstar/hover-target.mjs";
import { animationVariants } from "./molstar/animation-variants.mjs";
import { pendingPrograms } from "./molstar/pending-programs.mjs";

// One list for all product builds. Omitting patches means verification only.
// See devguide/molstar_compatibility.md for controls and retirement criteria.
const reviews = [
  { id: "component-cache", patches: [componentCache] },
  { id: "image-assets" },
  { id: "image-illumination" },
  { id: "picking-readiness", patches: [pickingReadiness] },
  { id: "pick-fence", patches: [pickFence] },
  { id: "pick-linking", patches: [pickLinking] },
  { id: "hover-target", patches: [hoverTarget] },
  { id: "marking-preparation", patches: [markingPreparation] },
  { id: "marking-depth", patches: [markingDepth] },
  { id: "depth-levels", patches: [depthLevels] },
  { id: "animation-variants", patches: animationVariants },
  { id: "clip-state", patches: [clipState] },
  { id: "section-progress", patches: sectionProgress },
  { id: "cylinder-near", patches: [cylinderNear] },
  { id: "cylinder-interior", patches: [cylinderInterior] },
  { id: "pending-programs", patches: [pendingPrograms] },
];

function applyEdits(source, { id, edits }) {
  for (const [anchor, replacement] of edits) {
    if (source.split(anchor).length !== 2) {
      throw new Error(`Mol* ${id} repair did not match exactly once.`);
    }
    source = source.replace(anchor, () => replacement);
  }
  return source;
}

async function verifiedSource(file, { id, digest }) {
  const bytes = await readFile(file);
  if (createHash("sha256").update(bytes).digest("hex") !== digest) {
    throw new Error(`Mol* ${id} source differs from reviewed bytes: ${file}`);
  }
  return bytes.toString("utf8");
}

async function reviewedInputs(root, version) {
  const inputs = new Map();
  for (const { id, patches = [] } of reviews) {
    const url = new URL(`./reviewed-${id}.json`, import.meta.url);
    const review = JSON.parse(await readFile(url, "utf8"));
    if (version !== review.version) {
      throw new Error(`Review Mol* ${version} ${id} compatibility before building (${review.issue}).`);
    }
    const targets = new Map(patches.map(({ target, edits }) => [target, edits]));
    if (targets.size !== patches.length) throw new Error(`Duplicate Mol* ${id} review target.`);
    if (!Object.keys(review.files).length || patches.some(patch => !review.files[patch.target])) {
      throw new Error(`Missing Mol* ${id} review target.`);
    }
    for (const [file, digest] of Object.entries(review.files)) {
      if (!/^lib\/(?:[a-z0-9-]+\/)+[a-z0-9-]+(?:\.(?:glsl|frag|vert))?\.js$/.test(file)) {
        throw new Error(`Unexpected Mol* review path: ${file}`);
      }
      const existing = inputs.get(file);
      const edits = targets.get(file);
      if (existing && (existing.digest !== digest || (existing.edits && edits))) {
        throw new Error(`Conflicting Mol* reviews for ${file}.`);
      }
      if (!existing || edits) inputs.set(file, { id, digest, edits, path: path.join(root, file) });
    }
  }
  return inputs;
}

export function molstarCompatibilityPlugin() {
  return {
    name: "molsysviewer-molstar-compatibility",
    async setup(build) {
      const metadata = createRequire(import.meta.url).resolve("molstar/package.json");
      const { name, version } = JSON.parse(await readFile(metadata, "utf8"));
      if (name !== "molstar") throw new Error("Expected the installed Mol* package.");
      const inputs = await reviewedInputs(path.dirname(metadata), version);
      // Check even lazy paths before emitting a bundle, then use exactly the
      // verified bytes on load. Shared witnesses can have only one writer.
      await Promise.all([...inputs.values()].map(input => verifiedSource(input.path, input)));
      const files = [...inputs.keys()].map(file => file.replaceAll("/", "[\\\\/]").replaceAll(".", "\\."));
      const filter = new RegExp(`[\\\\/](${files.join("|")})$`);
      build.onLoad({ filter, namespace: "file" }, async ({ path: file }) => {
        const relative = filter.exec(file)[1].replaceAll("\\", "/");
        const input = inputs.get(relative);
        if (file !== input.path) throw new Error(`Unexpected Mol* provider for ${relative}: ${file}`);
        const source = await verifiedSource(file, input);
        const contents = input.edits ? applyEdits(source, input) : source;
        return { contents, loader: "js", resolveDir: path.dirname(file) };
      });
    },
  };
}
