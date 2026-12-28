import { sourceAtomIndex } from "../plugin/atom-indices";
import type { PluginContext } from "molstar/lib/mol-plugin/context";
import { Color } from "molstar/lib/mol-util/color";
import { Location } from "molstar/lib/mol-model/location";
import { StructureElement, Bond } from "molstar/lib/mol-model/structure";
import { ColorTheme } from "molstar/lib/mol-theme/color";
import { ThemeDataContext } from "molstar/lib/mol-theme/theme";
import { ParamDefinition as PD } from "molstar/lib/mol-util/param-definition";
import { MsvPhysicochemicalColorThemeName, MsvPhysicochemicalColorThemeProvider } from "./physicochemical-color";

const DEFAULT_BASE_THEME = { name: "element-symbol", params: {} };

export const MsvPerAtomColorThemeName = "msv-per-atom" as const;

const MsvPerAtomColorThemeParams = {
    // Mol* compares theme props before uploading a replacement colour texture.
    revision: PD.Numeric(0, {}, { isHidden: true }),
    base: PD.Value(DEFAULT_BASE_THEME as { name: string; params?: any }, { isHidden: true }),
};

type MsvPerAtomColorThemeParams = typeof MsvPerAtomColorThemeParams;

function createBaseTheme(ctx: ThemeDataContext, base: { name: string; params?: any } | undefined) {
    const spec = base?.name && base.name !== MsvPerAtomColorThemeName ? base : DEFAULT_BASE_THEME;
    if (spec.name === MsvPhysicochemicalColorThemeName) {
        return MsvPhysicochemicalColorThemeProvider.factory(ctx, {
            ...MsvPhysicochemicalColorThemeProvider.defaultValues,
            ...(spec.params ?? {}),
        });
    }
    const provider = (ColorTheme.BuiltIn as any)[spec.name] as ColorTheme.Provider | undefined;
    const fallback = ColorTheme.BuiltIn["element-symbol"] as ColorTheme.Provider;
    const selected = provider ?? fallback;
    return selected.factory(ctx, {
        ...selected.defaultValues,
        ...(spec.params ?? {}),
    });
}

function baseColor(baseTheme: any, location: Location, isSecondary: boolean): Color {
    if ("color" in baseTheme && typeof baseTheme.color === "function") {
        return baseTheme.color(location, isSecondary);
    }
    return ColorTheme.Empty.color(location, isSecondary);
}

/** One provider and source-index map per Mol* plugin, even in a shared JS runtime. */
function createAtomColors() {
    const colors = new Map<number, number>();
    let revision = 0;

    function factory(ctx: ThemeDataContext, props: PD.Values<MsvPerAtomColorThemeParams>): ColorTheme<MsvPerAtomColorThemeParams, "groupInstance"> {
        const baseTheme = createBaseTheme(ctx, props.base);

        // Theme locations use model indices; the received color map uses the
        // MolSys source axis. Bonds resolve their unit ordinal before that mapping.
        const colorFor = (atomIndex: number, location: Location): Color => {
            const c = colors.get(atomIndex);
            return c !== undefined ? Color(c) : baseColor(baseTheme, location, false);
        };

        return {
            factory,
            granularity: "groupInstance",
            color: (location: Location): Color => {
                if (StructureElement.Location.is(location)) {
                    return colorFor(sourceAtomIndex(location.unit.model, location.element), location);
                }
                // Bond visuals (ball-and-stick, line, …) are colored from their
                // first atom; without this branch every bond fell back to the base
                // theme, which made per-atom colors invisible on those
                // representations.
                if (Bond.isLocation(location)) {
                    return colorFor(sourceAtomIndex(location.aUnit.model, location.aUnit.elements[location.aIndex]), location);
                }
                return baseColor(baseTheme, location, false);
            },
            props,
        };
    }

    const provider: ColorTheme.Provider<MsvPerAtomColorThemeParams, typeof MsvPerAtomColorThemeName> = {
        name: MsvPerAtomColorThemeName,
        label: "MSV Per-Atom Color",
        category: ColorTheme.Category.Atom,
        factory,
        getParams: () => MsvPerAtomColorThemeParams,
        defaultValues: PD.getDefaultValues(MsvPerAtomColorThemeParams),
        isApplicable: (ctx: ThemeDataContext) => !!ctx.structure,
    };

    return {
        provider,
        get revision() { return revision; },
        get size() { return colors.size; },
        get: (index: number) => colors.get(index),
        set(indices: number[], rgb: number[], replace = true) {
            if (replace) colors.clear();
            const count = Math.min(indices.length, rgb.length);
            for (let i = 0; i < count; i++) colors.set(indices[i], rgb[i]);
            revision++;
        },
        clear(indices?: number[]) {
            if (indices) {
                for (const index of indices) colors.delete(index);
            } else colors.clear();
            revision++;
        },
    };
}

const stores = new WeakMap<PluginContext, ReturnType<typeof createAtomColors>>();

export function perAtomColors(plugin: PluginContext) {
    let store = stores.get(plugin);
    if (!store) {
        store = createAtomColors();
        stores.set(plugin, store);
    }
    return store;
}
