import { Structure } from "molstar/lib/mol-model/structure";

import { ActiveSelectionItem, ActiveSelectionPayload, ActiveSelectionSetOperation, type GroupSelectionItem, type PickingLevel, type SelectionModifiers } from "../managers/active-selection";
import { AddLabelMessage } from "../messages/viewer-messages";
import type { ScalarScale } from "../messages/scalar-scale";
import { ContextMenuTarget } from "./context-menu";
import {
    makeButton,
    makeCheckboxRow,
    makeRowElement,
    makeSectionHeader,
    makeSettingsCard,
    makeStyledSelect,
    makeSwitch,
} from "./panels/ui-helpers";
import { PanelContext, StudioPanel } from "./panels/types";
import { ViewportPanel } from "./panels/viewport-panel";
import { ExportPanel } from "./panels/export-panel";
import { MoviePanel, type MoviePanelState } from "./panels/movie-panel";
import { LayersPanel, LayerObjectSummary, LayerSummary } from "./panels/layers-panel";
import { RegionsPanel } from "./panels/regions-panel";
import { SelectionPanel } from "./panels/selection-panel";
import { SystemPanel } from "./panels/system-panel";
import { LoadPanel } from "./panels/load-panel";
import { WholePanel } from "./panels/whole-panel";
import { MeasuresPanel, MeasurementSeries, MeasurementSettings, MeasurementSummary } from "./panels/measures-panel";
import { AnnotationsPanel, AnnotationSettings, AnnotationSummary } from "./panels/annotations-panel";
import { InteractionsPanel } from "./panels/interactions-panel";
import type { InteractionSummariesMessage, InteractionInspection, InteractionInterfaceReport, InteractionSummary, ContactPersistenceReport } from "../managers/handlers/interaction-handlers";
import type { SetTrajectoryComparisonMessage, StudioCyclesState, StudioCyclesStill } from "../messages/viewer-messages";
import { ShapesPanel, ShapeRenderStatus, ShapeSummary } from "./panels/shapes-panel";
import { PanelShell } from "./panel-shell";
import { CompactPanelNavigation } from "./compact-panel-navigation";
import { FloatingPanelShell } from "./floating-panel-shell";
import { enablePanelTabReordering, readPanelTabOrder, writePanelTabOrder } from "./panel-tab-order";

const TAB_ORDER_STORAGE_KEY = "molsysviewer-studio-tab-order";

export type NavigateItem = {
    key?: string;
    title: string;
    subtitle?: string;
    active?: boolean;
    hidden?: boolean;
    broken?: boolean;
    brokenReason?: string;
    onActivate?: () => void;
    onToggleVisibility?: (hidden: boolean) => void;
    onDelete?: () => void;
};

export type SceneState = {
    styleTag?: string;
    preset?: string;
    figurePreset?: string;
    figureScale?: number;
    figureVariants?: string[];
    figureBackground?: string;
    figureIllumination?: import("../plugin/image-illumination").ImageIllumination;
    imageWidth?: number;
    imageHeight?: number;
    isDarkMode?: boolean;
    isSpinActive?: boolean;
    isSwingActive?: boolean;
    cameraMode?: "perspective" | "orthographic";
    fogEnabled?: boolean;
    fogIntensity?: number;
};

export type SectionSummary = {
    tag: string;
    owner?: string;
    point: [number, number, number];
    unit: string;
    normal: [number, number, number];
    invert: boolean;
    hidden: boolean;
};

export type SectionSettings = {
    activeSelectionCount: number;
    systemLoaded: boolean;
};

export type OnSelect = (items: ActiveSelectionItem[], op: ActiveSelectionSetOperation) => void;
export type OnInteraction = (item: ActiveSelectionItem, modifiers: SelectionModifiers) => void;
export type OnFocus = (item: ActiveSelectionItem) => void;
export type OnHover = (item: ActiveSelectionItem | null) => void;
export type OnContext = (item: ActiveSelectionItem, pageX: number, pageY: number) => void;
export type OnAnnotationContext = (target: ContextMenuTarget, pageX: number, pageY: number) => void;
export type SavedSelectionSummary = { tag: string; atom_count: number; element_level?: string; atom_indices?: number[] };
export type RegionSummary = {
    tag: string;
    atom_indices?: number[];
    owner?: string;
    atom_count: number;
    hidden: boolean;
    enabled?: boolean;
    layer?: string | null;
    mode?: "static" | "dynamic";
    frame_dependent?: boolean;
    representation?: string;
    preset?: string;
    representation_params?: Record<string, unknown>;
    overlap_tags?: string[];
    available_attributes?: string[];
    scalar_scale?: ScalarScale;
};
export type RegionDetails = {
    request_id?: number;
    tag: string;
    atom_count: number;
    group_count: number;
    chain_count: number;
    center_nm: number[];
    structure_index: number;
    provenance?: Record<string, unknown>;
    order?: number;
    mode?: "static" | "dynamic";
    broken?: boolean;
};
export type WholeSummary = {
    representation?: string | null;
    preset?: string | null;
    params: Record<string, unknown>;
    representation_python?: string;
    has_atom_colors?: boolean;
    visible: boolean;
    color_scheme?: string | null;
    scene_style_name?: string | null;
    available_attributes: string[];
    scalar_scale?: ScalarScale;
    color_schemes: string[];
    inheriting_region_count: number;
    none_state_region_count: number;
    covering_layer_count: number;
    composition?: Record<string, number>;
    contains?: Record<string, boolean>;
    session_size_warning?: string;
    load_demos?: string[];
    focus_presets?: string[];
    focus_overlays?: string[];
};
export type WholeDetails = {
    request_id?: number;
    atom_count: number;
    composition?: Record<string, number>;
    contains?: Record<string, boolean>;
    is_composed_of?: Record<string, boolean>;
    center_nm: number[];
    structure_index: number;
};
type WorkspaceOption = { id: string; title: string; subtitle?: string };
type PanelOption = { id: string; title: string; active?: boolean };
export type SelectionQuerySyntax = "MolSysMT" | "Indices";
export type SelectionQueryPreview = {
    request_id?: number;
    ok?: boolean;
    count?: number;
    error_message?: string;
    status?: "pending";
};

type TabKey = "load" | "system" | "whole" | "selection" | "regions" | "measures" | "interactions" | "annotations" | "shapes" | "layers" | "viewport" | "movie" | "export" | "settings";

export class GroupPanel {

    private readonly root: HTMLDivElement;
    private readonly toggleButton: HTMLButtonElement;
    private readonly body: HTMLDivElement;
    private readonly shell: PanelShell | FloatingPanelShell;

    // Left column: Tabs
    private readonly leftColumn: HTMLDivElement;
    private readonly tabsContainer: HTMLDivElement;
    private compactNavigation?: CompactPanelNavigation;
    private activeTab: TabKey = "system";
    private navigationChosen = false;
    private hasSystem = false;
    private readonly tabs: Map<TabKey, { button: HTMLButtonElement; badge: HTMLSpanElement }> = new Map();

    // Migrated subpanels (panel-per-module architecture)
    private readonly interactionsPanel: InteractionsPanel;
    private readonly interactionsSection: HTMLDivElement;
    private readonly shapesPanel: ShapesPanel;
    private readonly measuresPanel: MeasuresPanel;
    private readonly annotationsPanel: AnnotationsPanel;
    private readonly wholePanel: WholePanel;
    private readonly layersPanel: LayersPanel;
    private readonly viewportPanel: ViewportPanel;
    /** False in an exported page: the panels can show the scene but not change it. */
    private readonly hasAuthority: boolean = true;
    private readonly exportPanel: ExportPanel;
    private readonly moviePanel?: MoviePanel;
    private readonly regionsPanel: RegionsPanel;
    private readonly selectionPanel: SelectionPanel;
    private readonly systemPanel: SystemPanel;
    private readonly loadPanel?: LoadPanel;
    private readonly panels = new Map<TabKey, { section: HTMLDivElement; panel: StudioPanel }>();

    // Right column: Content Sections
    private readonly rightColumn: HTMLDivElement;
    private readonly systemSection: HTMLDivElement;
    private readonly wholeSection: HTMLDivElement;
    private readonly selectionSection: HTMLDivElement;
    private readonly regionsSection: HTMLDivElement;
    private readonly measuresSection: HTMLDivElement;
    private readonly annotationsSection: HTMLDivElement;
    private readonly shapesSection: HTMLDivElement;
    private readonly layersSection: HTMLDivElement;
    private readonly viewportSection: HTMLDivElement;
    private readonly exportSection: HTMLDivElement;
    private readonly settingsSection: HTMLDivElement;
    private readonly model?: any;

    private expanded = false;

    private onExpandedChange?: (expanded: boolean) => void;
    private onNavigateToWorkbench?: () => void;
    private onNavigateToSettings?: () => void;
    private runtimeVisibleOverride: boolean | null = null;
    private readonly sharedShell: boolean;
    private visible = false;


    constructor(
        private readonly host: HTMLElement,
        private readonly onSelect: OnSelect,
        private readonly onInteraction: OnInteraction,
        private readonly onFocus: OnFocus,
        private readonly onHover: OnHover,
        private readonly onContext: OnContext,
        private readonly onAnnotationContext: OnAnnotationContext,
        private readonly onActivateSavedSelection: (tag: string) => void,
        private readonly onFocusRegion: (tag: string) => void,
        private readonly onAction: ((action: string, details?: any) => void) | undefined,
        options?: { floating?: boolean; sharedShell?: FloatingPanelShell; model?: any; hasAuthority?: boolean; initialHasSystem?: boolean;
            atomColor?: (index: number) => number | undefined;
            canCompare?: boolean; canCompareTabs?: () => boolean; onTabCompared?: (panel: HTMLElement) => void },
    ) {
        this.model = options?.model;
        this.hasAuthority = options?.hasAuthority !== false;
        this.hasSystem = options?.initialHasSystem === true;
        const floating = options?.floating || !!options?.sharedShell;
        this.sharedShell = !!options?.sharedShell;
        this.shell = options?.sharedShell
            ? options.sharedShell
            : (floating
                ? new FloatingPanelShell(this.host, { title: "Studio", navButtonLabel: "Add-ons" })
                : new PanelShell(this.host, { title: "Studio", width: 560, toggleWidth: 26, navButtonLabel: "Add-ons" }));
        this.root = this.shell.root;
        // Only the dock translates the entire Studio hierarchy on each
        // toggle. Let the browser reuse that surface across the slide.
        if (!floating) this.root.style.willChange = "transform";
        this.toggleButton = this.shell.toggleButton;

        if (options?.sharedShell) {
            this.body = document.createElement("div");
            Object.assign(this.body.style, {
                display: "none",
                flexDirection: "row",
                overflow: "hidden",
                gap: "0",
                width: "100%",
                height: "100%",
            });
            this.shell.content.appendChild(this.body);
        } else {
            this.body = this.shell.content;
            Object.assign(this.body.style, {
                flexDirection: "row",
                overflow: "hidden",
                gap: "0",
            });
        }

        this.root.setAttribute("data-molsysviewer-group-panel", "true");
        this.toggleButton.setAttribute("data-molsysviewer-group-panel-toggle", "true");
        this.shell.titleElement.setAttribute("data-molsysviewer-group-panel-title", "true");
        if (!this.sharedShell) {
            this.toggleButton.addEventListener("click", (event) => {
                event.preventDefault();
                event.stopPropagation();
                this.expanded = !this.expanded;
                this.applyExpandedState();
            });
            this.shell.navButton?.addEventListener("click", (event) => {
                event.preventDefault();
                event.stopPropagation();
                this.onNavigateToWorkbench?.();
            });
        }

        this.body.setAttribute("data-molsysviewer-group-panel-body", "true");
        Object.assign(this.body.style, {
            flexDirection: "row",
            overflow: "hidden",
            gap: "0",
        });

        // ── Left column: Navigation Tabs ───────────────────────────
        this.leftColumn = document.createElement("div");
        this.leftColumn.setAttribute("data-molsysviewer-group-panel-left", "true");
        Object.assign(this.leftColumn.style, {
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            width: "180px",
            minWidth: "180px",
            height: "100%",
            paddingRight: "8px",
            borderRight: "1px solid rgba(255,255,255,0.06)",
            boxSizing: "border-box",
        });
        this.body.appendChild(this.leftColumn);

        // Container for top navigation tabs
        this.tabsContainer = document.createElement("div");
        Object.assign(this.tabsContainer.style, {
            display: "flex",
            flexDirection: "column",
            gap: "6px",
            width: "100%",
            overflowY: "auto",
            overflowX: "hidden",
            flex: "1 1 0",
        });
        this.leftColumn.appendChild(this.tabsContainer);
        enablePanelTabReordering(this.tabsContainer, () => {
            writePanelTabOrder(TAB_ORDER_STORAGE_KEY, this.getTabOrder());
            this.updateCompactNavigation();
        });

        // Container for bottom settings tab
        const bottomContainer = document.createElement("div");
        Object.assign(bottomContainer.style, {
            display: "flex",
            flexDirection: "column",
            gap: "4px",
            width: "100%",
            borderTop: "1px solid rgba(255,255,255,0.06)",
            paddingTop: "8px",
            marginTop: "8px",
            flex: "0 0 auto",
        });
        this.leftColumn.appendChild(bottomContainer);

        // ⚙ Settings Button at the bottom
        const settingsBtn = document.createElement("button");
        settingsBtn.type = "button";
        settingsBtn.setAttribute("data-molsysviewer-group-settings-btn", "true");
        settingsBtn.title = "Choose whether and where canvas controls hide automatically.";
        Object.assign(settingsBtn.style, {
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: "2px",
            width: "100%",
            padding: "8px 12px",
            borderRadius: "8px",
            border: "0",
            background: "transparent",
            color: "rgba(244,244,245,0.68)",
            textAlign: "left",
            cursor: "pointer",
            transition: "all 0.15s ease-in-out",
        });
        settingsBtn.addEventListener("mouseenter", () => {
            if (this.activeTab !== "settings") {
                settingsBtn.style.background = "rgba(255,255,255,0.04)";
                settingsBtn.style.color = "rgba(244,244,245,0.9)";
            }
        });
        settingsBtn.addEventListener("mouseleave", () => {
            if (this.activeTab !== "settings") {
                settingsBtn.style.background = "transparent";
                settingsBtn.style.color = "rgba(244,244,245,0.68)";
            }
        });
        settingsBtn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            this.switchTab("settings");
        });

        const settingsTitle = document.createElement("div");
        Object.assign(settingsTitle.style, { fontSize: "12px", fontWeight: "600" });
        settingsTitle.textContent = "⚙ Settings";
        settingsBtn.appendChild(settingsTitle);

        const settingsBadge = document.createElement("span");
        Object.assign(settingsBadge.style, {
            fontSize: "10px",
            color: "rgba(244,244,245,0.48)",
        });
        settingsBadge.textContent = "Canvas controls";
        settingsBtn.appendChild(settingsBadge);

        bottomContainer.appendChild(settingsBtn);
        this.tabs.set("settings", { button: settingsBtn, badge: settingsBadge });

        // ── Right column: Content Viewport ──────────────────────────
        this.rightColumn = document.createElement("div");
        this.rightColumn.setAttribute("data-molsysviewer-group-panel-right", "true");
        Object.assign(this.rightColumn.style, {
            display: "flex",
            flexDirection: "column",
            flex: "1 1 0",
            minWidth: "0",
            overflow: "hidden",
            paddingLeft: "12px",
        });
        this.body.appendChild(this.rightColumn);

        if (!this.hasAuthority) this.rightColumn.appendChild(this.buildNoSessionNotice());

        // Create Sections
        const loadSection = this.hasAuthority ? this.createSection("load") : undefined;
        if (loadSection) this.loadPanel = new LoadPanel(this.makePanelContext("load"), () => this.openSection("system"));
        this.systemSection = this.createSection("system");
        this.wholeSection = this.createSection("whole");
        this.wholePanel = new WholePanel(this.makePanelContext("whole"), this.hasAuthority);
        this.selectionSection = this.createSection("selection");
        this.regionsSection = this.createSection("regions");
        this.regionsPanel = new RegionsPanel(this.makePanelContext("regions"), this.onFocusRegion, this.hasAuthority);
        this.selectionPanel = new SelectionPanel(this.makePanelContext("selection"), this.onSelect,
            this.onActivateSavedSelection, (tag) => this.regionsPanel.hasRegion(tag), this.hasAuthority);
        this.measuresSection = this.createSection("measures");
        this.measuresPanel = new MeasuresPanel(this.makePanelContext("measures"), this.hasAuthority);
        this.annotationsSection = this.createSection("annotations");
        this.annotationsPanel = new AnnotationsPanel(
            this.makePanelContext("annotations"),
            atomIndices => this.onFocus({
                source_kind: "annotation",
                annotation_kind: "label",
                atom_indices: atomIndices,
                group_indices: [],
                chain_indices: [],
                entity_indices: [],
            }),
            this.hasAuthority,
        );
        this.interactionsSection = this.createSection("interactions");
        this.interactionsPanel = new InteractionsPanel(this.makePanelContext("interactions"), this.hasAuthority);
        this.shapesSection = this.createSection("shapes");
        this.shapesPanel = new ShapesPanel(this.makePanelContext("shapes"));
        this.layersSection = this.createSection("layers");
        this.layersPanel = new LayersPanel(this.makePanelContext("layers"));
        this.viewportSection = this.createSection("viewport");
        this.viewportPanel = new ViewportPanel(this.makePanelContext("viewport"), options?.canCompare, options?.canCompareTabs, () => {
            if (this.expanded && this.visible && this.activeTab === "viewport") options?.onTabCompared?.(this.shell.panel);
        }, this.hasAuthority);
        const movieSection = this.hasAuthority ? this.createSection("movie") : undefined;
        if (movieSection) this.moviePanel = new MoviePanel(this.makePanelContext("movie"));
        this.exportSection = this.createSection("export");
        this.exportPanel = new ExportPanel(this.makePanelContext("export"), this.hasAuthority,
            () => this.switchTab("export"));
        this.settingsSection = this.createSection("settings");

        this.systemPanel = new SystemPanel(this.makePanelContext("system"), {
            onSelect: this.onSelect,
            onInteraction: this.onInteraction,
            onFocus: this.onFocus,
            onHover: this.onHover,
            onContext: this.onContext,
            onAnnotationContext: this.onAnnotationContext,
            atomColor: options?.atomColor,
            onLoad: () => this.openSystemLoading(),
            onRebuilt: (naturalVisible: boolean) => {
                // The override is honoured in *both* directions, as its
                // `boolean | null` type has always promised. It used to force only
                // hidden, so a host that legitimately has no structure — the
                // popped-out Studio window, whose panel snapshot carries UI state
                // and deliberately no geometry — had no way to say "show anyway".
                // The System subpanel having nothing to draw was silently read as
                // the whole panel having nothing to draw, hiding Whole, Selections,
                // Regions and the rest, which render from summaries alone.
                // A live empty view still has Load and shape-only workspaces.
                // Hierarchy absence during rebuilding must not hide Studio.
                this.visible = this.runtimeVisibleOverride ?? (this.hasAuthority || naturalVisible);
                this.updateBodyDisplay();
                if (!this.sharedShell && !this.visible && this.expanded) this.expanded = false;
                if (this.visible) this.applyExpandedState();
            },
        }, this.hasAuthority);
        // Register the subpanels and build their tabs, mounting each into its
        // section. Adding a subpanel is a single registry entry.
        const registryMap = new Map<TabKey, [string, string, HTMLDivElement, StudioPanel]>([
            ["system", ["System", "Molecular Hierarchy & Sequence", this.systemSection, this.systemPanel]],
            ["selection", ["Selections", "None", this.selectionSection, this.selectionPanel]],
            ["whole", ["Whole", "Overall Representation & Presets", this.wholeSection, this.wholePanel]],
            ["regions", ["Regions", "0", this.regionsSection, this.regionsPanel]],
            ["annotations", ["Annotations", "0", this.annotationsSection, this.annotationsPanel]],
            ["measures", ["Measures", "0", this.measuresSection, this.measuresPanel]],
            ["interactions", ["Interactions", "0", this.interactionsSection, this.interactionsPanel]],
            ["shapes", ["Shapes", "0", this.shapesSection, this.shapesPanel]],
            ["layers", ["Layers", "0", this.layersSection, this.layersPanel]],
            ["viewport", ["Viewport", "Dark", this.viewportSection, this.viewportPanel]],
            ["export", ["Export", "None", this.exportSection, this.exportPanel]],
        ]);
        if (loadSection && this.loadPanel) {
            registryMap.set("load", ["Load", "Molecular systems", loadSection, this.loadPanel]);
        }
        if (movieSection && this.moviePanel) registryMap.set("movie", ["Movie", "Empty", movieSection, this.moviePanel]);

        const defaultOrder: TabKey[] = [
            ...(this.hasAuthority ? ["load" as TabKey] : []),
            "system",
            "selection",
            "whole",
            "regions",
            "annotations",
            "measures",
            "interactions",
            "shapes",
            "layers",
            "viewport",
            ...(this.hasAuthority ? ["movie" as TabKey] : []),
            "export",
        ];
        let tabOrder = [...defaultOrder];
        const savedOrder = readPanelTabOrder(TAB_ORDER_STORAGE_KEY);
        if (savedOrder?.every(k => k === "load" || defaultOrder.includes(k as TabKey))) {
            const retained = savedOrder.filter((k): k is TabKey => defaultOrder.includes(k as TabKey));
            tabOrder = [...retained, ...defaultOrder.filter(k => !retained.includes(k))];
            if (this.hasAuthority && !savedOrder.includes("load")) {
                tabOrder = tabOrder.filter(key => key !== "load");
                tabOrder.splice(Math.max(0, tabOrder.indexOf("system")), 0, "load");
            }
        }

        for (const key of tabOrder) {
            const entry = registryMap.get(key);
            if (entry) {
                const [title, badge, section, panel] = entry;
                this.addTab(key, title, badge);
                panel.mount(section);
                this.panels.set(key, { section, panel });
            }
        }

        // Show the default tab.
        this.compactNavigation = new CompactPanelNavigation(this.body, this.leftColumn, this.rightColumn,
            "Studio section", value => this.switchTab(value as TabKey));
        this.updateCompactNavigation();
        this.switchTab(this.hasAuthority && !this.hasSystem ? "load" : "system", false);
        this.loadPanel?.setSystemAvailable(this.hasSystem);
    }

    /**
     * Say, before anything is clicked, what this Studio can and cannot do here.
     *
     * An exported page builds the same Studio a notebook does, and every one of
     * its controls asks Python to change the scene and waits for the projection
     * back — measured: 127 `onAction` call sites across ten panels, and not one
     * that acts locally. With no session there is nothing to wait for.
     *
     * Nothing is disabled or dimmed. The panels still *show* the scene
     * correctly — regions, annotations, measurements, sections — and that
     * information is worth reading, scrolling and selecting. Hiding a working
     * thing to signal a broken one is its own kind of dishonesty. So the panel
     * states the situation once, and the seam in `index.ts` answers anyone who
     * clicks anyway.
     */
    private buildNoSessionNotice(): HTMLDivElement {
        const notice = document.createElement("div");
        notice.setAttribute("data-molsysviewer-no-session", "true");
        Object.assign(notice.style, {
            margin: "0 0 10px 0", padding: "8px 10px", borderRadius: "6px",
            font: "11px/1.5 system-ui, sans-serif",
            background: "rgba(120, 53, 15, 0.25)",
            border: "1px solid rgba(180, 120, 40, 0.45)",
            color: "inherit",
        });
        notice.appendChild(document.createTextNode(
            "Exported view: the panels show this scene, but changing it needs a running "
            + "MolSysViewer session — a Jupyter notebook or the desktop application. ",
        ));
        const link = document.createElement("a");
        link.href = "https://www.uibcdf.org/molsysviewer";
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "How to run it";
        Object.assign(link.style, { color: "#8ab4f8", textDecoration: "underline", whiteSpace: "nowrap" });
        notice.appendChild(link);
        return notice;
    }

    private createSection(key: TabKey): HTMLDivElement {
        const section = document.createElement("div");
        section.setAttribute("data-molsysviewer-group-panel-section", key);
        Object.assign(section.style, {
            display: "none",
            flexDirection: "column",
            flex: "1 1 0",
            minHeight: "0",
            gap: "12px",
            overflowY: "auto",
        });
        this.rightColumn.appendChild(section);
        return section;
    }

    private addTab(key: TabKey, title: string, initialBadge: string): void {
        const button = document.createElement("button");
        button.setAttribute("data-molsysviewer-group-panel-tab", key);
        const tooltips: Record<string, string> = {
            load: "Load molecular systems, combine complementary files, or add trajectory structures.",
            system: "Molecular hierarchy, chain sequence, and group-level selections.",
            whole: "Global representation styling, visual presets, and overall system view.",
            selection: "Create, view, and modify active and saved selection queries.",
            regions: "Define and style spatial regions, boolean composition, and overlap inspection.",
            measures: "Measure distances, angles, and dihedrals between atoms.",
            annotations: "View and customize textual labels, 3D annotations, and overlays.",
            interactions: "Calculate, load, display and inspect interaction analyses (experimental).",
            shapes: "Manage custom 3D geometric shapes and objects in the scene.",
            layers: "Group scene objects in layers and control their visibility.",
            viewport: "Adjust background color, lighting, camera, and display parameters.",
            movie: "Author, preview and export a Movie from the current scene (experimental).",
            export: "Download PNG images and HTML views; save or restore scene states and experimental sessions.",
        };
        const tooltip = tooltips[key];
        if (tooltip) {
            button.title = tooltip;
        }
        Object.assign(button.style, {
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: "2px",
            width: "100%",
            padding: "8px 12px",
            borderRadius: "8px",
            border: "0",
            background: "transparent",
            color: "rgba(244,244,245,0.68)",
            textAlign: "left",
            cursor: "pointer",
            transition: "all 0.15s ease-in-out",
        });

        button.draggable = true;

        button.addEventListener("mouseenter", () => {
            if (this.activeTab !== key) {
                button.style.background = "rgba(255,255,255,0.04)";
                button.style.color = "rgba(244,244,245,0.9)";
            }
        });
        button.addEventListener("mouseleave", () => {
            if (this.activeTab !== key) {
                button.style.background = "transparent";
                button.style.color = "rgba(244,244,245,0.68)";
            }
        });
        button.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            this.switchTab(key);
        });

        const titleDiv = document.createElement("div");
        Object.assign(titleDiv.style, {
            fontSize: "12px",
            fontWeight: "600",
        });
        titleDiv.textContent = title;

        const badge = document.createElement("span");
        Object.assign(badge.style, {
            fontSize: "10px",
            color: "rgba(244,244,245,0.48)",
        });
        badge.textContent = initialBadge;

        button.appendChild(titleDiv);
        button.appendChild(badge);
        this.tabsContainer.appendChild(button);

        this.tabs.set(key, { button, badge });
    }

    /** Open an existing Studio section without changing scene or selection. */
    openSection(key: string): boolean {
        if (!this.tabs.has(key as TabKey)) return false;
        this.switchTab(key as TabKey);
        if (this.compactNavigation?.select.style.display === "block") this.compactNavigation.select.focus();
        else this.tabs.get(key as TabKey)?.button.focus();
        return true;
    }

    private switchTab(key: TabKey, explicit = true): void {
        if (explicit) this.navigationChosen = true;
        this.activeTab = key;
        if (this.compactNavigation) this.compactNavigation.select.value = key;

        // Reset all tabs styles
        for (const [tabKey, { button, badge }] of this.tabs.entries()) {
            button.setAttribute("aria-current", tabKey === key ? "page" : "false");
            if (tabKey === key) {
                Object.assign(button.style, {
                    background: "rgba(255,255,255,0.08)",
                    color: "#f4f4f5",
                    borderLeft: "3px solid #6366f1",
                    paddingLeft: "9px",
                });
                badge.style.color = "rgba(244,244,245,0.8)";
            } else {
                Object.assign(button.style, {
                    background: "transparent",
                    color: "rgba(244,244,245,0.68)",
                    borderLeft: "0",
                    paddingLeft: "12px",
                });
                badge.style.color = "rgba(244,244,245,0.48)";
            }
        }

        // Toggle section visibility via the registry, driving render-on-show.
        for (const [tabKey, entry] of this.panels.entries()) {
            const isActive = tabKey === key;
            entry.section.style.display = isActive ? "flex" : "none";
            entry.panel.setVisible(isActive && (tabKey !== "system" || this.expanded && this.visible));
        }
        this.settingsSection.style.display = key === "settings" ? "flex" : "none";

        if (key === "settings") {
            this.renderSettingsSection();
        }
    }

    setStructure(structure: Structure | undefined): void {
        this.systemPanel.setStructure(structure);
        this.updateSystemAvailability(!!structure?.units.length);
    }

    get panelContentWidth(): number {
        return this.shell.width;
    }

    isVisible(): boolean {
        return this.visible;
    }

    setExpanded(expanded: boolean): void {
        this.expanded = expanded;
        this.applyExpandedState();
    }

    openSystemLoading(): void {
        if (!this.hasAuthority) return;
        this.setRuntimeVisible(true);
        this.switchTab("load");
        this.setExpanded(true);
        this.loadPanel?.open();
    }

    updateOpeningProgress(message: import("../messages/viewer-messages").OpeningProgress): void {
        if (message.action === "load_systems") this.loadPanel?.updateOpeningProgress(message);
        if (message.action === "restore_work_file") this.exportPanel.updateOpeningProgress(message);
    }

    updateSystemLoading(requestId: string, ok: boolean, atoms?: number, structures?: number, sources?: number, error?: string): void {
        const matched = this.loadPanel?.updateResult(requestId, ok, atoms, structures, sources, error);
        if (matched && ok && (atoms ?? 0) > 0) {
            this.hasSystem = true;
            this.loadPanel?.setSystemAvailable(true);
            if (this.activeTab === "load") this.switchTab("system", false);
        }
    }

    updateSystemFiles(result: import("../messages/viewer-messages").SystemFileBrowseResult): void {
        this.loadPanel?.updateFiles(result);
    }

    setLoadSystemRevision(revision: number | undefined): void {
        this.loadPanel?.setSystemRevision(revision);
    }

    updateStudioAction(result: import("./panels/saved-list-tools").StudioActionResult): void {
        // Saved-selection editors can create another domain's object. Only the
        // matching request owner consumes a reply; the domain stays canonical.
        for (const { panel } of this.panels.values()) {
            if ("updateStudioAction" in panel) (panel as import("./panels/base-panel").BasePanel).updateStudioAction(result);
        }
    }

    isExpanded(): boolean {
        return this.expanded;
    }

    setOnExpandedChange(callback: ((expanded: boolean) => void) | undefined): void {
        this.onExpandedChange = callback;
    }

    setOnNavigateToWorkbench(callback: (() => void) | undefined, label = "Add-ons"): void {
        this.onNavigateToWorkbench = callback;
        if (!this.sharedShell) {
            this.shell.setNavButtonLabel(callback ? label : undefined);
        }
    }

    setOnNavigateToSettings(callback: (() => void) | undefined): void {
        this.onNavigateToSettings = callback;
    }

    setRuntimeVisible(visible: boolean | null): void {
        if (this.runtimeVisibleOverride === visible) return;
        this.runtimeVisibleOverride = visible;
        // Apply it here rather than leaving it for the next `onRebuilt`. That
        // callback fires when the System subpanel rebuilds, which needs a
        // structure — so on a host that has none, setting the override alone
        // changed nothing and the panel stayed hidden. Storing an instruction and
        // waiting for an event that is not coming is the same shape as the bug
        // this override exists to fix.
        if (visible !== null) {
            this.visible = visible;
            this.updateBodyDisplay();
            if (!this.sharedShell && !this.visible && this.expanded) this.expanded = false;
            if (this.visible) this.applyExpandedState();
        }
        this.render();
    }

    setWorkspaces(items: WorkspaceOption[], currentId: string, onSelect: ((workspaceId: string) => void) | undefined): void {
        this.shell.setOnSelectWorkspace(onSelect);
        this.shell.setWorkspaceOptions(items, currentId);
    }

    setPanelStack(items: PanelOption[], onSelect: ((panelId: string) => void) | undefined): void {
        if (!this.sharedShell) {
            this.shell.setOnSelectPanel(onSelect);
            this.shell.setPanelOptions(items);
        }
    }

    updateSelection(selection: ActiveSelectionPayload): void {
        this.systemPanel.updateSelection(selection);
        this.selectionPanel.updateSelection(selection);
        this.regionsPanel.setCurrentSelection(selection);
        this.measuresPanel.setCurrentSelection(selection);
        this.annotationsPanel.setCurrentSelection(selection);
        this.shapesPanel.setCurrentSelection(selection);
        this.interactionsPanel.setSelection(selection);
    }

    updateSelectionHistoryState(state: { canUndo: boolean; canRedo: boolean }): void {
        this.selectionPanel.updateHistory(state);
        this.wholePanel.updateHistory(state);
        this.regionsPanel.updateHistory(state);
    }

    setPickingLevel(level: PickingLevel): void { this.selectionPanel.setPickingLevel(level); }

    setSavedSelections(items: SavedSelectionSummary[]): void {
        this.selectionPanel.setSavedSelections(items);
        this.regionsPanel.setSavedSelections(items);
        this.measuresPanel.setSavedSelections(items);
        this.annotationsPanel.setSavedSelections(items);
        this.shapesPanel.setSavedSelections(items);
        this.interactionsPanel.setSavedSelections(items);
    }

    updateSelectionQueryPreview(preview: SelectionQueryPreview): void {
        if (this.regionsPanel.updatePreview(preview)) return;
        if (this.measuresPanel.updatePreview(preview)) return;
        if (this.annotationsPanel.updatePreview(preview)) return;
        if (this.interactionsPanel.updateQuery(preview)) return;
        this.selectionPanel.updatePreview(preview);
    }



    setRegionMarks(items: RegionSummary[]): void {
        this.systemPanel.setRegions(items);
    }

    setRegions(items: RegionSummary[]): void {
        this.setRegionMarks(items);
        this.regionsPanel.setRegions(items);
        this.layersPanel.setRegions(items);
    }

    setRegionStyleOptions(options: { representations: string[]; presets: string[]; wholeHidden?: boolean }): void {
        this.regionsPanel.setStyleOptions(options);
    }

    setWholeSummary(summary: WholeSummary | null): void {
        this.wholePanel.setSummary(summary);
        this.systemPanel.setColorScheme(summary?.color_scheme === "physicochemical" ? "physicochemical" : "neutral");
        this.exportPanel.setSessionSizeWarning(summary?.session_size_warning ?? "");
        if (summary?.load_demos) this.loadPanel?.setDemos(summary.load_demos);
        this.selectionPanel.setFocusStyles(summary?.focus_presets ?? [], summary?.focus_overlays ?? []);
    }

    updateWholeDetails(details: WholeDetails): void {
        this.wholePanel.updateDetails(details);
    }

    updateRegionDetails(details: RegionDetails): void {
        this.regionsPanel.updateDetails(details);
    }

    updateInteractionCreation(requestId: number, ok: boolean, name?: string, error?: string): void { this.interactionsPanel.updateCreationResult(requestId, ok, name, error); }

    setInteractions(message: InteractionSummariesMessage): void { this.interactionsPanel.setSummary(message); }
    setInteractionFrame(items: InteractionSummary[], frame: number): void { this.interactionsPanel.setFrame(items, frame); }
    updateInteractionInspection(requestId: number, result: InteractionInspection): void { this.interactionsPanel.updateInspection(requestId, result); }
    updateInteractionInterface(requestId: string, result: InteractionInterfaceReport): void {
        this.interactionsPanel.updateInterfaceReport(requestId, result);
    }
    updateContactPersistence(requestId: string, result?: ContactPersistenceReport, error?: string): void {
        this.interactionsPanel.updateContactPersistence(requestId, result, error);
    }

    setShapes(items: ShapeSummary[], renderStatuses?: ReadonlyMap<string, ShapeRenderStatus>): void {
        this.shapesPanel.setShapes(items, renderStatuses);
    }

    updateShapeRenderStatus(status: ShapeRenderStatus): void {
        this.shapesPanel.updateRenderStatus(status);
    }

    setLayerObjects(items: LayerObjectSummary[]): void {
        this.layersPanel.setObjects(items);
    }

    setLayers(items: LayerSummary[]): void {
        this.layersPanel.setLayers(items);
    }

    /** Build the narrow context injected into a migrated subpanel. */
    private makePanelContext(key: TabKey): PanelContext {
        return {
            onAction: (action, details) => {
                if (!this.hasAuthority && action !== "download_image" && action !== "reset_view") {
                    this.onAction?.(action, details);
                    if (["create_shape", "create_measurement", "create_annotation", "create_layer", "save_selection",
                        "rename_selection", "create_region_from_selection", "create_region_from_saved_selection",
                        "create_label_from_saved_selection", "batch_scene_objects"].includes(action)) {
                        throw new Error("This action needs a running MolSysViewer session. The exported scene is unchanged.");
                    }
                    return;
                }
                this.onAction?.(action, details);
            },
            setBadge: (text) => {
                const badge = this.tabs.get(key)?.badge;
                // Replacing an identical text node on each frame can relayout
                // the entire molecular hierarchy, even in a collapsed panel.
                if (badge && badge.textContent !== text) badge.textContent = text;
            },
        };
    }

    setAnnotations(items: AnnotationSummary[], settings: AnnotationSettings): void {
        this.annotationsPanel.setAnnotations(items, settings);
        this.exportPanel.setSystemLoaded(settings.systemLoaded);
    }

    setMeasurements(items: MeasurementSummary[], settings: MeasurementSettings): void {
        this.systemPanel.setMeasurements(items);
        this.measuresPanel.setMeasurements(items, settings);
    }

    refreshExpandedMeasurementSeries(tags: Set<string>): void {
        this.measuresPanel.refreshExpandedSeries(tags);
    }

    updateMeasurementSeries(payload: MeasurementSeries): void {
        this.measuresPanel.updateSeries(payload);
    }

    setScene(state: SceneState): void {
        this.viewportPanel.setScene(state);
        this.exportPanel.setScene(state);
    }

    setTrajectoryComparison(comparison: SetTrajectoryComparisonMessage["comparison"], revision: number, frame: number, frameCount: number): void {
        this.viewportPanel.setTrajectoryComparison(comparison, revision, frame, frameCount);
    }

    setComparisonPick(side: "Left" | "Right", atoms: number[], paired: number[]): void {
        this.viewportPanel.setComparisonPick(side, atoms, paired);
    }

    setImageDimensions(width: number, height: number): void {
        this.exportPanel.setImageDimensions(width, height);
    }
    setImageSource(source: "local" | "associated" | "unavailable"): void { this.exportPanel.setImageSource(source); }
    setImageResult(pending: boolean, message: string): void { this.exportPanel.setImageResult(pending, message); }
    receiveCyclesStill(still: StudioCyclesStill): void { void this.exportPanel.receiveCyclesStill(still); }
    setCyclesState(state: StudioCyclesState): void { this.exportPanel.setCyclesState(state); }
    clearCyclesStill(): void { this.exportPanel.clearCyclesStill(); }
    setMovieState(state: MoviePanelState): void { this.moviePanel?.setState(state); }

    setSections(items: SectionSummary[], settings: SectionSettings): void {
        this.viewportPanel.setSections(items, settings);
    }

    updateContextTarget(target: ContextMenuTarget | null): void {
        this.systemPanel.updateContextTarget(target);
    }

    inspectContextTarget(target: ContextMenuTarget, frame?: number): void { this.systemPanel.inspectTarget(target, frame); }
    clearContextInspection(): void { this.systemPanel.clearInspection(); }
    stageShapeContext(atoms: number[]): void { this.shapesPanel.stageContextAtoms(atoms); }
    stageInteractionContext(atoms: number[], calculate: boolean): void { this.interactionsPanel.stageContextAtoms(atoms, calculate); }
    inspectInteractionOccurrence(tag: string, identity: unknown): void { this.interactionsPanel.inspectOccurrence(tag, identity); }
    openInteractionObject(tag: string): void { this.interactionsPanel.openObject(tag); }
    openRegionObject(tag: string): void { this.regionsPanel.openObject(tag); this.openSection("regions"); }
    openContextObject(kind: "annotation" | "shape" | "measurement", tag: string, editText = false): void {
        if (kind === "annotation") this.annotationsPanel.openObject(tag, editText);
        else if (kind === "shape") this.shapesPanel.openObject(tag);
        else this.measuresPanel.openObject(tag);
        this.openSection(kind === "annotation" ? "annotations" : kind === "shape" ? "shapes" : "measures");
    }

    addLabelOverlay(msg: AddLabelMessage): void {
        this.systemPanel.addLabelOverlay(msg);
    }

    clearAnnotationOverlays(): void {
        this.systemPanel.clearAnnotationOverlays();
    }

    clearAnnotationOverlaysByTag(tag?: string): void {
        this.systemPanel.clearAnnotationOverlaysByTag(tag);
    }

    retagAnnotationOverlays(oldTag: string, newTag: string): void {
        this.systemPanel.retagAnnotationOverlays(oldTag, newTag);
    }

    /** Hierarchy relayed from a host, for an endpoint with no structure. */
    setHierarchyItems(items: GroupSelectionItem[]): void {
        this.systemPanel.setHierarchyItems(items);
        this.updateSystemAvailability(items.length > 0);
    }

    private updateSystemAvailability(available: boolean): void {
        this.hasSystem = available;
        this.loadPanel?.setSystemAvailable(available);
        if (!this.navigationChosen && !this.loadPanel?.isPending()) {
            this.switchTab(available || !this.hasAuthority ? "system" : "load", false);
        }
    }

    dispose(): void {
        this.compactNavigation?.dispose();
        this.exportPanel.clearCyclesStill();
        this.systemPanel.dispose();
        this.measuresPanel.dispose();
        if (!this.sharedShell) {
            this.shell.dispose();
        }
    }

    private updateBodyDisplay(): void {
        if (this.sharedShell) {
            this.body.style.display = (this.visible && this.expanded) ? "flex" : "none";
        } else {
            this.shell.setVisible(this.visible);
        }
        this.syncSystemVisibility();
    }

    private applyExpandedState(): void {
        if (this.sharedShell) {
            this.updateBodyDisplay();
        } else {
            this.shell.setExpanded(this.expanded);
            this.syncSystemVisibility();
        }
        this.onExpandedChange?.(this.expanded);
    }

    private syncSystemVisibility(): void {
        this.systemPanel.setVisible(this.visible && this.expanded && this.activeTab === "system");
    }

    render(): void {
        this.systemPanel.rebuild();
    }


    private makeSectionHeader(title: string): HTMLDivElement {
        return makeSectionHeader(title);
    }

    // Compact header for the System tab, hosting the residue color-scheme (🎨) toggle.
    // The palette button used to live in a section titled "Structure"; the navigate-panel
    // redesign renamed that section to the "System" tab, so it is re-anchored here.




    // ── 1. Selection Section Rendering ───────────────────────



    // ── 2. Regions Section Rendering ─────────────────────────

    // ── 5. Viewport Section Rendering ────────────────────────

    // ── Helper UI Constructors ──────────────────────────────
    private makeButton(text: string, onClick: () => void): HTMLButtonElement {
        return makeButton(text, onClick);
    }

    private makeRowElement(
        titleText: string,
        subtitleText: string,
        onActivate?: () => void,
        onDelete?: () => void,
        visibility?: { hidden?: boolean; onToggleVisibility?: (hidden: boolean) => void },
        onStyle?: () => void
    ): HTMLDivElement {
        return makeRowElement(titleText, subtitleText, onActivate, onDelete, visibility, onStyle);
    }

    private makeSettingsCard(titleText: string): HTMLDivElement {
        return makeSettingsCard(titleText);
    }

    private makeCheckboxRow(labelText: string, checked: boolean, onChange: (checked: boolean) => void): HTMLLabelElement {
        return makeCheckboxRow(labelText, checked, onChange);
    }

    private makeStyledSelect(
        options: Array<string | { value: string; label: string }>,
        selectedValue: string,
        onChange: (value: string) => void,
    ): HTMLSelectElement {
        return makeStyledSelect(options, selectedValue, onChange);
    }

    private renderSettingsSection(): void {
        this.settingsSection.replaceChildren();
        this.settingsSection.appendChild(this.makeSectionHeader("Viewer Settings"));

        const grid = document.createElement("div");
        Object.assign(grid.style, {
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
            gap: "10px",
            paddingBottom: "10px",
        });
        this.settingsSection.appendChild(grid);

        // Viewport Controls preferences card
        const configCard = this.makeSettingsCard("Viewport Controls");
        grid.appendChild(configCard);

        const autohideRow = document.createElement("div");
        Object.assign(autohideRow.style, {
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            width: "100%",
            marginTop: "4px",
        });
        configCard.appendChild(autohideRow);

        const autohideLabel = document.createElement("span");
        autohideLabel.textContent = "Autohide Controls";
        Object.assign(autohideLabel.style, {
            fontSize: "11px",
            color: "rgba(244,244,245,0.8)",
            lineHeight: "1.3",
        });
        autohideRow.appendChild(autohideLabel);

        const autohideEnabled = this.model ? !!this.model.get("autohide_controls") : true;

        const autohideToggleTrack = makeSwitch("Autohide Controls", autohideEnabled, () => {
            if (this.model) {
                const hadFocus = autohideToggleTrack === this.body.ownerDocument.activeElement;
                this.model.set("autohide_controls", !this.model.get("autohide_controls"));
                this.model.save_changes();
                this.renderSettingsSection();
                if (hadFocus) this.settingsSection.querySelector<HTMLButtonElement>('[role="switch"]')?.focus();
            }
        });
        autohideToggleTrack.disabled = !this.model;
        autohideRow.appendChild(autohideToggleTrack);
        const scopeLabel = document.createElement("label");
        scopeLabel.textContent = "Reveal controls near";
        Object.assign(scopeLabel.style, { display: "block", fontSize: "11px", marginTop: "10px" });
        const scopeSelect = this.makeStyledSelect([
            { value: "controls", label: "Buttons" }, { value: "canvas", label: "Entire canvas" },
        ], this.model?.get("autohide_scope") || "controls", value => {
            this.model?.set("autohide_scope", value);
            this.model?.save_changes();
        });
        scopeSelect.setAttribute("aria-label", "Controls reveal area");
        scopeSelect.setAttribute("data-molsysviewer-autohide-scope", "true");
        scopeSelect.disabled = !autohideEnabled;
        scopeLabel.appendChild(scopeSelect);
        configCard.appendChild(scopeLabel);
    }

    private getTabOrder(): TabKey[] {
        const order: TabKey[] = [];
        for (let i = 0; i < this.tabsContainer.children.length; i++) {
            const child = this.tabsContainer.children[i];
            const key = child.getAttribute("data-molsysviewer-group-panel-tab");
            if (key) {
                order.push(key as TabKey);
            }
        }
        return order;
    }

    private updateCompactNavigation(): void {
        this.compactNavigation?.update([...this.getTabOrder(), "settings" as TabKey].map(value => ({ value,
            label: this.tabs.get(value)?.button.querySelector("div")?.textContent?.replace("⚙ ", "") || value })), this.activeTab);
    }
}
