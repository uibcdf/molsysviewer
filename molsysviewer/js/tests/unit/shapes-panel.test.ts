import assert from "node:assert";
import test from "node:test";

import { isPocketDisplay, ShapesPanel, SHAPE_STYLE_CONTROLS, type ShapeSummary } from "../../src/ui/panels/shapes-panel";

class FakeElement {
    constructor(public readonly tagName = "div") {}
    readonly style: Record<string, string> = {};
    readonly children: FakeElement[] = [];
    textContent = "";
    title = "";
    type = "";
    value = "";
    min = "";
    max = "";
    step = "";
    placeholder = "";
    disabled = false;
    private readonly attributes = new Map<string, string>();
    private readonly listeners = new Map<string, Array<(event?: any) => void>>();

    appendChild(child: FakeElement) { this.children.push(child); return child; }
    replaceChildren(...children: FakeElement[]) { this.children.length = 0; this.children.push(...children); }
    setAttribute(name: string, value: string) { this.attributes.set(name, value); }
    getAttribute(name: string) { return this.attributes.get(name); }
    addEventListener(name: string, handler: (event?: any) => void) {
        const handlers = this.listeners.get(name) ?? [];
        handlers.push(handler);
        this.listeners.set(name, handlers);
    }
    dispatch(name: string, event: any = { preventDefault() {}, stopPropagation() {} }) {
        for (const handler of this.listeners.get(name) ?? []) handler(event);
    }
}

function installFakeDom() {
    const previousDocument = (globalThis as any).document;
    (globalThis as any).document = { createElement: (tag: string) => new FakeElement(tag) };
    return () => { (globalThis as any).document = previousDocument; };
}

function collect(root: FakeElement, attribute: string): FakeElement[] {
    const out: FakeElement[] = [];
    const walk = (node: FakeElement) => {
        if (node.getAttribute(attribute) !== undefined) out.push(node);
        for (const child of node.children) walk(child);
    };
    walk(root);
    return out;
}

function byAttribute(root: FakeElement, attribute: string, value: string): FakeElement {
    const found = collect(root, attribute).find(node => node.getAttribute(attribute) === value);
    assert.ok(found, `missing [${attribute}="${value}"]`);
    return found;
}

function summary(op: string): ShapeSummary {
    const grid_spacing = { magnitude: 1, unit: "angstrom" } as const;
    return {
        op,
        kind: op.slice(4).split("_").join("-"),
        tag: "shape1",
        title: "Shape",
        hidden: false,
        atomIndices: [],
        color: "#123456",
        nColors: 2,
        pocketDisplay: op === "add_pocket_blob" ? { grid_spacing, smoothing: 1, wireframe: false, wireframe_size: 1 }
            : op === "add_pocket_surface" ? { grid_spacing, smoothing: 1.5, radius_offset: { ...grid_spacing, magnitude: 0 } } : undefined,
        radius: { magnitude: 3, unit: "angstrom" },
        nRadii: 2,
        alpha: 0.6,
        radiusScale: 1.2,
        lengthScale: 1.4,
        broken: false,
    };
}

const controlAttribute: Record<string, string> = {
    color: "data-molsysviewer-shape-color",
    colors: "data-molsysviewer-shape-color",
    alpha: "data-molsysviewer-shape-alpha",
    radius: "data-molsysviewer-shape-radius",
    radii: "data-molsysviewer-shape-radius",
    radius_scale: "data-molsysviewer-shape-radius-scale",
    length_scale: "data-molsysviewer-shape-length-scale",
    pocket_display: "data-molsysviewer-pocket-grid-spacing",
};

const EXPECTED_STYLE_CONTROLS: Readonly<Record<string, readonly string[]>> = {
    add_sphere: ["color", "alpha", "radius"],
    add_network_links: ["colors", "alpha", "radii"],
    add_channel_tube: ["colors", "alpha", "radii"],
    add_tetrahedra: ["colors", "alpha"],
    add_triangle_faces: ["colors", "alpha"],
    add_anisotropy_ellipsoids: ["colors", "alpha"],
    add_pharmacophore_features: ["colors", "alpha", "radii"],
    add_interaction_sites: ["colors", "alpha", "radii"],
    add_displacement_vectors: ["radius_scale", "length_scale"],
    add_pocket_blob: ["colors", "alpha", "radii", "radius_scale", "pocket_display"],
    add_pocket_surface: ["colors", "alpha", "pocket_display"],
    add_alpha_sphere_set: ["color", "alpha"],
    add_hbonds: [],
    add_rings: [],
    add_scalar_isosurface: [],
};

test("ShapesPanel derives exactly the editable controls from every wire op", () => {
    const restore = installFakeDom();
    try {
        assert.deepStrictEqual(Object.keys(SHAPE_STYLE_CONTROLS).sort(), Object.keys(EXPECTED_STYLE_CONTROLS).sort());
        for (const [op, expected] of Object.entries(EXPECTED_STYLE_CONTROLS)) {
            const host = new FakeElement();
            const panel = new ShapesPanel({ onAction: () => {}, setBadge: () => {} });
            panel.mount(host as any);
            panel.setVisible(true);
            panel.setShapes([summary(op)]);
            byAttribute(host, "data-molsysviewer-shape-more", "shape1").dispatch("click");

            const actual = new Set<string>();
            for (const [control, attribute] of Object.entries(controlAttribute)) {
                if (collect(host, attribute).length > 0) actual.add(control);
            }
            const normalizedExpected = new Set(expected.map(control =>
                control === "colors" ? "color" : control === "radii" ? "radius" : control
            ));
            const normalizedActual = new Set([...actual].map(control =>
                control === "colors" ? "color" : control === "radii" ? "radius" : control
            ));
            assert.deepStrictEqual(normalizedActual, normalizedExpected, op);
            assert.strictEqual(
                collect(host, "data-molsysviewer-shape-no-style").length > 0,
                expected.length === 0,
                `${op} no-style state`,
            );
        }
    } finally {
        restore();
    }
});

test("Pocket settings use committed fields, explicit lengths and only applicable controls", () => {
    const restore = installFakeDom();
    try {
        const actions: unknown[] = [];
        const host = new FakeElement();
        const panel = new ShapesPanel({ onAction: (a, d) => actions.push([a, d]), setBadge: () => {} });
        panel.mount(host as any);
        panel.setVisible(true);
        const wall = summary("add_pocket_surface");
        const fill = summary("add_pocket_blob");
        panel.setShapes([wall]);
        byAttribute(host, "data-molsysviewer-shape-more", "shape1").dispatch("click");
        assert.equal(collect(host, "data-molsysviewer-pocket-mode").length, 0);
        const offset = byAttribute(host, "data-molsysviewer-pocket-radius-offset", "shape1");
        assert.equal(offset.value, "0");
        offset.value = "0.6";
        offset.dispatch("input");
        assert.deepEqual(actions, []);
        offset.dispatch("change");
        panel.setShapes([fill]);
        assert.equal(collect(host, "data-molsysviewer-pocket-radius-offset").length, 0);
        assert.equal(collect(host, "data-molsysviewer-pocket-wireframe-size").length, 0);
        const mode = byAttribute(host, "data-molsysviewer-pocket-mode", "shape1");
        mode.value = "Wireframe";
        mode.dispatch("change");
        assert.deepEqual(actions, [
            ["set_shape_pocket_display", { tag: "shape1", shape_op: wall.op, field: "radius_offset",
                value: { magnitude: 0.6, unit: "angstrom" } }],
            ["set_shape_pocket_display", { tag: "shape1", shape_op: fill.op, field: "wireframe", value: true }],
        ]);
        assert.equal(isPocketDisplay(wall.op, fill.pocketDisplay), false);
        assert.equal(isPocketDisplay(fill.op, wall.pocketDisplay), false);
        assert.equal(isPocketDisplay(fill.op, { ...fill.pocketDisplay!, grid_spacing: { magnitude: 1, unit: "nm" as any } }), false);
        assert.equal(collect(host, "data-molsysviewer-pocket-section").length, 0);
        for (const shape of [wall, fill]) {
            panel.setShapes([{ ...shape, canSection: true }]);
            byAttribute(host, "data-molsysviewer-pocket-section", "shape1").dispatch("click");
            assert.deepEqual(actions.at(-1), ["create_section_from_pocket", { tag: "shape1", shape_op: shape.op }]);
        }
        panel.setShapes([{ ...wall, broken: true, canSection: true }]);
        assert.equal(collect(host, "data-molsysviewer-pocket-section").length, 0);
        panel.setShapes([{ ...fill, pocketDisplay: undefined }]);
        assert.equal(collect(host, "data-molsysviewer-pocket-grid-spacing").length, 0);
    } finally {
        restore();
    }
});

test("Pocket levels emit only the edited value and its index and threshold", () => {
    const restore = installFakeDom();
    try {
        const host = new FakeElement();
        const actions: unknown[] = [];
        const panel = new ShapesPanel({
            onAction: (action, details) => actions.push([action, details]),
            setBadge: () => {},
        });
        panel.mount(host as any);
        panel.setVisible(true);
        panel.setShapes([{ ...summary("add_pocket_surface"), color: "#00ff00", isoStyles: [
            { level: 0.25, color: "#00ff00", alpha: 0.35 }, { level: 0.5, color: "#ffaa55", alpha: 0.6 },
        ] }]);
        byAttribute(host, "data-molsysviewer-shape-more", "shape1").dispatch("click");
        const inner = byAttribute(host, "data-molsysviewer-shape-iso-color", "shape1:1");
        const outer = byAttribute(host, "data-molsysviewer-shape-iso-alpha", "shape1:0");
        assert.equal(inner.value, "#ffaa55");
        assert.equal(outer.value, "0.35");
        inner.value = "#aabbcc";
        inner.dispatch("input");
        outer.value = "0.22";
        outer.dispatch("input");
        assert.deepEqual(actions, [
            ["set_shape_color", { tag: "shape1", color: "#aabbcc", iso_index: 1, iso_level: 0.5 }],
            ["set_shape_alpha", { tag: "shape1", alpha: 0.22, iso_index: 0, iso_level: 0.25 }],
        ]);
    } finally {
        restore();
    }
});

test("ShapesPanel routes lifecycle, style, units and diagnostics through panel actions", () => {
    const restore = installFakeDom();
    try {
        const host = new FakeElement();
        const actions: Array<[string, Record<string, unknown> | undefined]> = [];
        const panel = new ShapesPanel({
            onAction: (action, details) => actions.push([action, details]),
            setBadge: () => {},
        });
        panel.mount(host as any);
        panel.setVisible(true);
        panel.setShapes([summary("add_sphere")], new Map([["shape1", {
            tag: "shape1", op: "add_sphere", frame: 42, status: "invalid-indices", reason: "invalid coordinates",
        }]]));

        assert.ok(byAttribute(host, "data-molsysviewer-shape-render-warning", "shape1").textContent.includes("frame 42"));
        byAttribute(host, "data-molsysviewer-shape-visibility", "shape1").dispatch("click");
        byAttribute(host, "data-molsysviewer-shape-more", "shape1").dispatch("click");
        const radius = byAttribute(host, "data-molsysviewer-shape-radius", "shape1");
        radius.value = "4.5";
        radius.dispatch("focus");
        radius.dispatch("input");
        radius.dispatch("change");

        assert.deepStrictEqual(actions, [
            ["toggle_shape_visibility", { tag: "shape1" }],
            ["begin_scene_history_coalescing", undefined],
            ["set_shape_radius", { tag: "shape1", radius: { magnitude: 4.5, unit: "angstrom" } }],
            ["end_scene_history_coalescing", undefined],
        ]);
    } finally {
        restore();
    }
});

test("ShapesPanel routes every lifecycle and style affordance through the closed action seam", () => {
    const restore = installFakeDom();
    try {
        const host = new FakeElement();
        const actions: Array<[string, Record<string, unknown> | undefined]> = [];
        const panel = new ShapesPanel({
            onAction: (action, details) => actions.push([action, details]),
            setBadge: () => {},
        });
        panel.mount(host as any);
        panel.setVisible(true);
        panel.setShapes([summary("add_sphere")]);

        byAttribute(host, "data-molsysviewer-shape-focus", "shape1").dispatch("click");
        byAttribute(host, "data-molsysviewer-shape-visibility", "shape1").dispatch("click");
        byAttribute(host, "data-molsysviewer-shape-more", "shape1").dispatch("click");
        const rename = byAttribute(host, "data-molsysviewer-shape-rename", "shape1");
        rename.value = "renamed";
        byAttribute(host, "data-molsysviewer-shape-rename-confirm", "shape1").dispatch("click");
        const layer = byAttribute(host, "data-molsysviewer-shape-layer", "shape1");
        layer.value = "analysis";
        byAttribute(host, "data-molsysviewer-shape-layer-confirm", "shape1").dispatch("click");
        byAttribute(host, "data-molsysviewer-shape-delete", "shape1").dispatch("click");

        panel.setShapes([summary("add_sphere")]);

        const color = byAttribute(host, "data-molsysviewer-shape-color", "shape1");
        color.value = "#abcdef";
        color.dispatch("input");
        const alpha = byAttribute(host, "data-molsysviewer-shape-alpha", "shape1");
        alpha.value = "0.75";
        alpha.dispatch("input");
        const radius = byAttribute(host, "data-molsysviewer-shape-radius", "shape1");
        radius.value = "5";
        radius.dispatch("input");
        for (const action of ["show_all_shapes", "hide_all_shapes"]) {
            byAttribute(host, "data-molsysviewer-shape-global-action", action).dispatch("click");
        }

        panel.setShapes([summary("add_displacement_vectors")]);
        const radiusScale = byAttribute(host, "data-molsysviewer-shape-radius-scale", "shape1");
        radiusScale.value = "1.5";
        radiusScale.dispatch("input");
        const lengthScale = byAttribute(host, "data-molsysviewer-shape-length-scale", "shape1");
        lengthScale.value = "2";
        lengthScale.dispatch("input");

        assert.deepStrictEqual(actions, [
            ["focus_shape", { tag: "shape1" }],
            ["toggle_shape_visibility", { tag: "shape1" }],
            ["rename_shape", { tag: "shape1", new_tag: "renamed" }],
            ["set_shape_layer", { tag: "shape1", layer: "analysis" }],
            ["delete_shape", { tag: "shape1" }],
            ["set_shape_color", { tag: "shape1", color: "#abcdef" }],
            ["set_shape_alpha", { tag: "shape1", alpha: 0.75 }],
            ["set_shape_radius", { tag: "shape1", radius: { magnitude: 5, unit: "angstrom" } }],
            ["show_all_shapes", undefined],
            ["hide_all_shapes", undefined],
            ["set_shape_scale", { tag: "shape1", kind: "radius_scale", value: 1.5 }],
            ["set_shape_scale", { tag: "shape1", kind: "length_scale", value: 2 }],
        ]);
    } finally {
        restore();
    }
});

test("ShapesPanel identifies the addon that created a shape", () => {
    const restore = installFakeDom();
    try {
        const host = new FakeElement();
        const panel = new ShapesPanel({ onAction: () => {}, setBadge: () => {} });
        panel.mount(host as any);
        panel.setVisible(true);
        panel.setShapes([{ ...summary("add_sphere"), owner: "elastnetmt" }]);

        assert.strictEqual(
            byAttribute(host, "data-molsysviewer-shape-identity", "shape1").textContent,
            "sphere · shape1 · from elastnetmt",
        );
    } finally {
        restore();
    }
});
