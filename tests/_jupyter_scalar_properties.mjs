/** #408. Exercise the live panel, the kernel and the colour texture of the same view. */
import assert from "node:assert/strict";

export async function receiveScales({page, kernel, report, setStage}) {
    const run = (code, answer = "True") =>
        kernel(code + "\nprint('MSV_CAPTURE_JSON '+json.dumps(" + answer + "))");
    const controllerId = await run("", 'view.widget.runtime_viewer_id');
    const open = async section => page.evaluate(({section, controllerId}) => {
        const c = window.__captureControllers[0];
        if (!c.canvasHost.isConnected || c.model.get("runtime_viewer_id") !== controllerId
            || ![61, 62].includes(c.getStructureData()?.elementCount))
            throw Error("Unexpected scale controller");
        c.setPanelMode("navigate", true);
        if (!c.groupPanel.openSection(section)) throw Error("Missing Studio section");
    }, {section, controllerId});
    const whole = page.getByRole("figure", {name: "pLDDT scale for Whole"});
    const site = page.getByRole("figure", {name: "RMSF scale for region site"});
    const applyRange = async (card, unit, limit) => {
        await card.getByRole("spinbutton", {name: "Maximum (" + unit + ")"}).fill(String(limit));
        await card.getByRole("button", {name: "Apply range"}).press("Enter");
    };
    const texture = async rgb => page.waitForFunction(expected => {
        const c = window.__captureControllers[0];
        const ref = [...c.state.globalReprs][0];
        const repr = c.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
        const data = repr?.renderObjects[0]?.values.tColor?.ref.value.array;
        return data && expected.every((v, i) => data[i] === v);
    }, rgb);

    setStage("supplied score and missing key");
    await run(`
_pu = msv.pyunitwizard
view.whole.set_representation("spacefill")
_palette = [0x06263f, 0x239f95, 0xffdd56]
view.whole.set_color_by_property([90, 0, None, 70], indices=[0, 1, 2, 61], element="atom",
    name="pLDDT", source="Model <b>A</b>", palette=_palette, value_range=[0, 100], missing_color="#9888aa")
_score = view.whole.color_property
`);
    await open("whole");
    await whole.getByText("Missing · 1 of 4 mapped atoms (#9888aa)").waitFor();
    await whole.getByText("Source · Model <b>A</b>").waitFor();
    await whole.getByRole("img", {name: "0 maps to #06263f, 100 maps to #ffdd56"}).waitFor();
    await texture([255, 221, 86, 6, 38, 63, 152, 136, 170]);

    setStage("keyboard rescale and selection");
    await applyRange(whole, "dimensionless", -1);
    await whole.getByRole("status").getByText(/finite limits/).waitFor();
    await applyRange(whole, "dimensionless", 200);
    await whole.getByText(/0 to 200/).waitFor();
    await texture([35, 159, 149, 6, 38, 63, 152, 136, 170]);
    await run(`
assert view.whole.color_property == {**_score, "value_range":[0,200]}
view.active_selection.set([1, 5])
assert view._atom_color_map[1] == _palette[0] and view._atom_color_map[2] == 0x9888aa
`);
    await whole.getByText(/0 to 200/).waitFor();
    report.scalar_property_cases = 1;

    setStage("regional MolSysMT RMSF in nm and angstrom");
    await run(`
_ids = [4, 9, 10]
_rmsf = msm.structure.get_rmsf(view.molsys, selection=_ids)
_region = view.regions.add(atom_indices=_ids, tag="site")
def _mobility(unit):
    values = _pu.get_value(_rmsf, to_unit=unit)
    _region.set_color_by_property(_pu.quantity(values, unit), indices=_ids, element="atom",
        name="RMSF", source="MolSysMT · 0, 8, 3", value_range=_pu.quantity([0, 0.2], "nm"))
_mobility("nm")
`);
    await open("regions");
    const style = page.locator('[data-molsysviewer-region-style="site"]');
    await style.click();
    await site.getByText("RMSF · nanometer").waitFor();
    await applyRange(site, "nanometer", "0.6");
    await site.getByText(/0 to 0\.6/).waitFor();
    await run(`
assert _region.color_property["value_range"] == [0,0.6]
_nm = view._atom_color_map.copy()
assert len({_nm[i] for i in _ids}) == 3
_mobility("angstrom")
`);
    await site.getByText("RMSF · angstrom").waitFor();
    await applyRange(site, "angstrom", 6);
    await site.getByText(/0 to 6 ·/).waitFor();
    await run(`
assert _region.color_property["value_range"] == [0,6]
assert view._atom_color_map == _nm and view.active_selection.atom_indices == [1,5]
`);
    report.scalar_property_cases++;

    setStage("molecular edit and live MSV recovery");
    await run(`
view.apply_system_edit(msm.extract(view.molsys, selection=list(range(61)), to_form="molsysmt.MolSys"),
                       atom_index_map={i:i for i in range(61)}, load_blocks="collapse")
assert view.whole.color_property["source_indices"] == [0,1,2]
assert view.whole.color_property["values"] == [90,0,None]
def _read_layers():
    return view.whole.color_property, view.regions["site"].color_property, view._atom_color_map.copy()
_expected = _read_layers()
`);
    await page.waitForFunction(() => window.__captureControllers[0].getStructureData()?.elementCount === 61);
    await open("whole");
    await whole.getByText("Missing · 1 of 3 mapped atoms (#9888aa)").waitFor();
    await run(`
_scale_file = _output / "scales.msv"
await view.save_session_async(_scale_file)
view.reset_all_colors()
`);
    await whole.waitFor({state:"detached"});
    setStage("reopen the edited 61-atom session in the same widget");
    const original = await page.evaluateHandle(() => window.__captureControllers[0].getStructureData());
    await run(`
msv.load_session(_scale_file, view=view)
assert _read_layers() == _expected
`);
    await page.waitForFunction(old => {
        const current = window.__captureControllers[0].getStructureData();
        return current?.elementCount === 61 && current !== old;
    }, original);
    await original.dispose();
    await open("whole");
    await whole.getByText(/0 to 200/).waitFor();
    await texture([35, 159, 149, 6, 38, 63, 152, 136, 170]);
    await open("regions");
    if (!await site.isVisible()) await style.click();
    await site.getByText(/0 to 6 ·/).waitFor();
    report.scalar_property_cases++;

    setStage("supplied energies with a missing row and measured zero");
    await run(`
view.whole.set_color_by_property(_pu.quantity([-4.184, 0, 4.184, np.nan], "kJ/mol"),
    indices=[0, 1, 2, 3], element="group", name="Energy", source="Supplied energy fixture",
    value_range=_pu.quantity([-1, 1], "kcal/mol"), palette=_palette)
_energy = view.whole.color_property
np.testing.assert_allclose(_energy["value_range"], [-4.184, 4.184])
assert _energy["values"] == [-4.184, 0, 4.184, None]
`);
    await open("whole");
    const energy = page.getByRole("figure", {name: "Energy scale for Whole"});
    await energy.getByText("Energy · kilojoule / mole").waitFor();
    await energy.getByText(/Missing · 1 of 4 mapped groups/).waitFor();
    await applyRange(energy, "kilojoule / mole", 8);
    await energy.getByText(/to 8 ·/).waitFor();
    await run(`
assert view.whole.color_property == {**_energy, "value_range":[_energy["value_range"][0],8]}
`);
    report.scalar_property_cases++;

    setStage("constant scale with every score missing");
    await run(`
view.whole.set_color_by_property([None, None], indices=[0,1], element="group", name="Score",
    source="Supplied example", value_range=[0,0], palette=_palette)
`);
    const missing = page.getByRole("figure", {name: "Score scale for Whole"});
    await missing.getByText(/No measured values/).waitFor();
    await missing.getByRole("img", {name: "Single colour #06263f"}).waitFor();
    await missing.getByText(/Missing · 2 of 2 mapped groups/).waitFor();
    await missing.getByText(/Fixed at 0/).waitFor();
    report.scalar_property_cases++;
}
