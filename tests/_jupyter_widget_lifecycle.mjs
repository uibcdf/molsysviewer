/** Actual notebook disposal, weak native owners and an independent live witness. */
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';

const config=JSON.parse(await readFile(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS,'utf8'));
const output=dirname(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS);
const {chromium}=createRequire(config.viewer_root+'/molsysviewer/js/package.json')('playwright');
let browser,page,stage='bootstrap';
const cell=index=>page.locator('.jp-NotebookPanel:visible .jp-Cell').nth(index);
async function execute(index){
    await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
    await cell(index).locator('.cm-content').click();
    await page.getByRole('button',{name:/Run this cell and advance/}).click();
}
async function marker(text){
    await page.waitForFunction(text=>document.querySelector('.jp-OutputArea-error')
        || [...document.querySelectorAll('.jp-OutputArea-output')].some(node=>node.textContent.trim()===text),text);
    assert.equal(await page.locator('.jp-OutputArea-error').count(),0,'Notebook cell reported a Python exception');
    await page.getByText(text,{exact:true}).waitFor();
}
try {
    browser=await chromium.launch({headless:true,executablePath:process.env.PW_CHROMIUM_BIN||undefined,
        args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--js-flags=--expose-gc']});
    page=await browser.newPage({viewport:{width:1500,height:1200}});
    page.setDefaultTimeout(30000);
    await page.addInitScript(()=>{
        window.__lifecycleControllers=[];window.__lifecycleElements=[];
        let runtime;
        Object.defineProperty(window,'__molsysviewer_anywidget_runtime__',{configurable:true,get:()=>runtime,set(value){
            runtime=value;
            const C=value?.module?.MolSysViewerController;
            if(!C||C.create.__lifecycleWrapped)return;
            const create=C.create;
            const wrapped=async function(...args){
                const controller=await create.apply(this,args);
                window.__lifecycleControllers.push(new WeakRef(controller));
                return controller;
            };
            wrapped.__lifecycleWrapped=true;C.create=wrapped;
            const entry=value.module.default;
            value.module={...value.module,default:{...entry,async render(context){
                window.__lifecycleElements.push(new WeakRef(context.el));
                return entry.render(context);
            }}};
        }});
    });
    await page.goto(`http://127.0.0.1:${config.port}/lab/workspaces/lifecycle-${Date.now()}/tree/capture.ipynb?token=${config.token}`,{waitUntil:'domcontentloaded'});
    await cell(0).filter({hasText:'import molsysviewer as msv'}).waitFor();
    const no=page.getByRole('button',{name:'No',exact:true});
    if(await no.isVisible())await no.click();
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('HeapProfiler.enable');
    async function sample(){
        // WeakRef.deref protects its target until the current job ends.
        await page.evaluate(()=>new Promise(resolve=>setTimeout(resolve,0)));
        await cdp.send('HeapProfiler.collectGarbage');
        return page.evaluate(()=>window.__lifecycleControllers.map(ref=>ref.deref()).filter(Boolean)
            .map(controller=>({disposed:controller.disposed,connected:controller.canvasHost.isConnected,
                atoms:controller.getStructureData()?.elementCount??null})));
    }
    async function ready(index,count){
        await cell(index).locator('[data-molsysviewer-canvas-output]').first().scrollIntoViewIfNeeded();
        const handle=await page.waitForFunction(count=>window.__lifecycleControllers.some(ref=>{
            const controller=ref.deref();
            return controller?.canvasHost.isConnected&&controller.getStructureData()?.elementCount===count;
        }),count);
        await handle.dispose();
    }
    stage='lifecycle open';
    await execute(0);await marker('LIFETIME_WITNESS');await ready(0,22);
    await execute(1);await marker('LIFETIME_VICTIM');await ready(1,62);
    assert.equal((await sample()).filter(item=>item.connected).length,2);
    const initial=await page.evaluate(()=>{
        const controllers=window.__lifecycleControllers.map(ref=>ref.deref());
        const retired=controllers.find(controller=>controller.getStructureData()?.elementCount===62);
        const structure=retired.getStructureData(),model=structure.model,x=model.atomicConformation.x;
        window.__lifecycleNative={structure:new WeakRef(structure),model:new WeakRef(model),axis:new WeakRef(x),buffer:new WeakRef(x.buffer)};
        const witness=controllers.find(controller=>controller.getStructureData()?.elementCount===22);
        return {witness:Array.from(witness.getStructureData().model.atomicConformation.x),retired_buffer_bytes:x.buffer.byteLength};
    });
    stage='lifecycle close';
    await execute(2);await marker('LIFETIME_CLOSED');
    const detached=await page.waitForFunction(()=>window.__lifecycleControllers.filter(ref=>ref.deref()?.canvasHost.isConnected).length===1);
    await detached.dispose();
    await execute(1);await marker('LIFETIME_CLEARED');
    await cell(1).locator('[data-molsysviewer-canvas-output]').waitFor({state:'detached'});
    stage='lifecycle collection';
    const samples=[await sample(),await sample()];
    const observed=await page.evaluate(async()=>{
        const retired=window.__lifecycleElements[1].deref();
        const witness=window.__lifecycleControllers.map(ref=>ref.deref()).find(controller=>controller?.canvasHost.isConnected);
        const canvas=witness.plugin.canvas3d;
        await new Promise((resolve,reject)=>{
            let replay=true;
            const subscription=canvas.didDraw.subscribe(()=>{if(replay)return;subscription.unsubscribe();clearTimeout(timer);resolve();});
            replay=false;
            const timer=setTimeout(()=>{subscription.unsubscribe();reject(new Error('Independent witness needs a fresh native draw'));},5000);
            canvas.requestDraw();
        });
        return {retired_callbacks:retired?['molsysviewerOpenPopup','molsysviewerClosePopup'].filter(name=>typeof retired[name]==='function'):[],
            native_collected:Object.fromEntries(Object.entries(window.__lifecycleNative).map(([name,ref])=>[name,!ref.deref()])),
            witness:Array.from(witness.getStructureData().model.atomicConformation.x)};
    });
    // Receive the backing storage too; collecting the model alone is insufficient.
    const evidence={outcome:'in_progress',initial,samples,...observed};
    await writeFile(output+'/lifecycle-observations.json',JSON.stringify(evidence,null,2));
    assert.deepEqual(observed.retired_callbacks,[],'Closed output must not retain live popup methods');
    for(const observedSample of samples)assert.deepEqual(observedSample,[{disposed:false,connected:true,atoms:22}]);
    for(const name of ['structure','model','axis','buffer'])assert.equal(observed.native_collected[name],true,`${name} must actually be collected`);
    assert.deepEqual(observed.witness,initial.witness,'Independent molecular data must survive disposal');
    await cdp.detach();
    await execute(3);await marker('LIFETIME_DONE');
    stage='lifecycle restored active selection';
    await execute(4);await marker('RESTORED_SELECTION_READY');await ready(4,62);
    const restoredSelection=await page.waitForFunction(()=>{
        const controller=window.__lifecycleControllers.map(ref=>ref.deref()).find(candidate=>candidate?.canvasHost.isConnected);
        if(controller?.trajectory.getTrajectoryState().currentFrame!==1) return false;
        return controller.currentActiveSelection?.atom_indices ?? false;
    });
    assert.deepEqual(await restoredSelection.jsonValue(),[0,2]);
    await restoredSelection.dispose();
    await execute(5);await marker('RESTORED_SELECTION_PRESERVED');
    evidence.restored_active_selection=true;

    stage='Studio clear view and reload';
    await execute(6);await marker('CLEAR_VIEW_READY');await ready(6,22);
    const outputPanel=cell(6).locator('[data-molsysviewer-canvas-output]');
    const loadTab=target=>target.locator('[data-molsysviewer-group-panel-tab="load"]');
    const compact=target=>target.getByRole('combobox',{name:'Studio section',exact:true});
    const openLoad=async target=>{
        await loadTab(target).or(compact(target)).filter({visible:true}).first().waitFor();
        if(await compact(target).isVisible())await compact(target).selectOption('load');
        else await loadTab(target).click();
    };
    const clear=target=>target.locator('[data-molsysviewer-clear-view="true"]');
    const confirmation=target=>target.getByRole('dialog',{name:'Clear View',exact:true});
    if(!await loadTab(outputPanel).isVisible()&&!await compact(outputPanel).isVisible()){
        const reveal=outputPanel.getByRole('button',{name:'Show canvas controls',exact:true});
        await reveal.focus();await reveal.press('Enter');
        await outputPanel.getByTitle('Panel mode (N / W)',{exact:true}).click();
    }
    await openLoad(outputPanel);
    await clear(outputPanel).click();
    await confirmation(outputPanel).getByRole('button',{name:'Cancel',exact:true}).click();
    await confirmation(outputPanel).waitFor({state:'hidden'});
    await execute(7);await marker('CLEAR_VIEW_CANCELLED');
    const opened=page.waitForEvent('popup');
    await outputPanel.getByTitle('Popout panel to external window',{exact:true}).click();
    const panel=await opened;
    await openLoad(panel);
    await clear(panel).click();
    await confirmation(panel).getByRole('button',{name:'Clear View',exact:true}).click();
    await panel.getByText('View cleared.',{exact:true}).waitFor();
    assert.equal(await clear(panel).isVisible(),false);
    await page.waitForFunction(()=>window.__lifecycleControllers.some(ref=>{
        const controller=ref.deref();
        return controller?.canvasHost.isConnected&&!controller.getStructureData();
    }));
    await execute(8);await marker('CLEAR_VIEW_EMPTY');
    const source=await page.evaluate(async()=>{
        const kernel=window.jupyterapp.shell.currentWidget.sessionContext.session.kernel;
        const request=kernel.requestExecute({code:`import json; print(json.dumps(str(msm.systems['pentalanine']['traj_pentalanine.h5msm'])))`});
        let path;
        request.onIOPub=message=>{
            if(message.header.msg_type==='stream'&&message.content.name==='stdout')path=JSON.parse(message.content.text);
        };
        const reply=await request.done;
        if(reply.content.status!=='ok'||!path)throw new Error('Could not resolve the bundled pentalanine source');
        return path;
    });
    await panel.getByLabel('File path or PDB ID',{exact:true}).fill(source);
    await panel.getByRole('button',{name:'Load system',exact:true}).click();
    await ready(6,62);
    await panel.close();
    await execute(9);await marker('CLEAR_VIEW_RELOADED');
    evidence.clear_view_from_studio_popup=true;
    evidence.outcome='passed';
    await writeFile(output+'/lifecycle-observations.json',JSON.stringify(evidence,null,2));
    await writeFile(output+'/observations.json',JSON.stringify({outcome:'passed'}));
    console.log('Actual Jupyter lifecycle, Studio cancellation, popup clear and same-view reload passed.');
}catch(error){
    await writeFile(output+'/observations.json',JSON.stringify({outcome:'failed',stage,error_type:error.name,error:String(error),stack:error.stack},null,2));
    console.error(error);process.exitCode=1;
}finally{
    await browser?.close();
}
