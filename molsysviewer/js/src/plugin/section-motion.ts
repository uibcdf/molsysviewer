import type { StructureComponentManager } from "molstar/lib/mol-plugin-state/manager/structure/component";

// The reviewed build accepts this hint only on setOptions. Stock Mol*
// ignores the extra argument. It never enters the saved component options.
type MovingSections = {
    setOptions(options: StructureComponentManager.Options, motion: "msv-section-motion"): Promise<void>;
};

export function moveSectionPlanes(manager: StructureComponentManager, options: StructureComponentManager.Options) {
    return (manager as MovingSections).setOptions(options, "msv-section-motion");
}
