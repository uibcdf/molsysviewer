import { Color } from "molstar/lib/mol-util/color";
import type { ColorListEntry } from "molstar/lib/mol-util/color/color";
import type { ColorListName } from "molstar/lib/mol-util/color/lists";
import { ColorScale } from "molstar/lib/mol-util/color/scale";

/** Keep caller order. Wall groups require a further source-to-subset mapping. */
export function pocketColors(values: number[], palette?: number[] | string, fallback: ColorListName = "rainbow"): Color[] {
    let min = Infinity, max = -Infinity;
    for (const value of values) {
        min = Math.min(min, value);
        max = Math.max(max, value);
    }
    const scale = ColorScale.create({
        domain: [min, max],
        listOrName: (palette?.length ? palette : fallback) as ColorListName | ColorListEntry[],
    });
    return values.map(value => scale.color(value));
}
