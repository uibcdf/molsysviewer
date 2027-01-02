import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile, writeFile} from 'node:fs/promises';
import {receiveJupyterMoving} from './_jupyter_moving_capture.mjs';
import {receiveJupyterMovie} from './_jupyter_movie.mjs';
import {receiveJupyterMovieStory} from './_jupyter_movie_story.mjs';

const config=JSON.parse(await readFile(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS,'utf8'));
const {chromium}=createRequire(config.viewer_root+'/molsysviewer/js/package.json')('playwright');
const report={scope:'Actual kernel, anywidget, Mol* and normal browser input; no installed/native-host qualification.',capture_restore_cases:0,strong_restore_cases:0,studio_cases:0,records:[],page_errors:[],runtime_console:[]};
let browser,page,stage='bootstrap';
const distance=(a,b)=>Math.max(...['position','target','up'].flatMap(key=>a[key].map((value,i)=>Math.abs(value-b[key][i]))));
const camera=target=>target.evaluate(()=>window.__captureControllers[0].getCameraSnapshot());

async function observeDraws(target){
 await target.evaluate(()=>{
  const c=window.__captureControllers[0];window.__captureDraws={count:0,snapshot:null};let replay=true;
  const trace=window.__captureCameraTrace={requests:[],poses:[],requestCount:0};
  const request=c.plugin.canvas3d.requestCameraReset;
  c.plugin.canvas3d.requestCameraReset=function(options){
   trace.requestCount++;
   trace.requests.push({time:performance.now(),frameToken:c.frameRequestToken,
    provider:typeof options?.snapshot,camera:c.getCameraSnapshot()});
   if(trace.requests.length>64)trace.requests.shift();
   return request.call(this,options);
  };
  c.plugin.canvas3d.didDraw.subscribe(()=>{
   if(replay){replay=false;return;}
   window.__captureDraws.count++;window.__captureDraws.snapshot=c.getCameraSnapshot();
   const snapshot=window.__captureDraws.snapshot,previous=trace.poses.at(-1)?.snapshot;
   if(!previous||['position','target','up'].some(key=>snapshot[key].some((value,i)=>Math.abs(value-previous[key][i])>1e-5))){
    trace.poses.push({time:performance.now(),frameToken:c.frameRequestToken,snapshot});
    if(trace.poses.length>64)trace.poses.shift();
   }
  });
 });
}

async function drawnCamera(target,mark,saved){
 await target.waitForFunction(({mark,saved})=>{
  const drawn=window.__captureDraws,now=drawn.snapshot;
  return drawn.count>mark&&now&&Math.max(...['position','target','up'].flatMap(key=>now[key].map((value,i)=>Math.abs(value-saved[key][i]))))<1e-4;
 },{mark,saved});
}

async function observeControllers(target){
 await target.addInitScript(()=>{
  // Retain real controllers without replacing any command or its result.
  let runtime;window.__captureControllers=[];
  Object.defineProperty(window,'__molsysviewer_anywidget_runtime__',{configurable:true,get:()=>runtime,set(value){
   runtime=value;const C=value?.module?.MolSysViewerController;if(!C)return;
   const create=C.create;C.create=async function(...args){
    const c=await create.apply(this,args);window.__captureControllers.push(c);
    const trace=window.__captureOperationTrace=[];
    const handle=c.handleMessage;
    c.handleMessage=function(message,...rest){
     const item={op:message?.op,started:performance.now()};trace.push(item);if(trace.length>256)trace.shift();
     const finish=error=>{item.finished=performance.now();if(error)item.error=error.name;};
     try{const result=handle.call(this,message,...rest);if(result?.then)result.then(()=>finish(),finish);else finish();return result;}
     catch(error){finish(error);throw error;}
    };
    return c;
   };
  }});
 });
 await target.addInitScript(observePopupChildren);
}

function observePopupChildren(){
  const open=window.open.bind(window);window.__capturePopups=[];
  window.open=(...args)=>{
   const popup=open(...args);if(!popup)return popup;
   window.__capturePopups.push(popup);
   const append=popup.Node.prototype.appendChild;
   popup.Node.prototype.appendChild=function(node){
    // Only the actual module bootstrap is an observation seam. A classic
    // test bundle also contains this text inside its embedded popup template;
    // rewriting that literal corrupts the inspector before it can run.
    if(node.tagName==='SCRIPT'&&node.type==='module'&&node.textContent.includes('await boot(module)'))node.textContent=node.textContent.replace('await boot(module)',`const create=module.MolSysViewerController.create;module.MolSysViewerController.create=async function(...args){const c=await create.apply(this,args);window.__captureControllers=[...(window.__captureControllers||[]),c];return c;};await boot(module)`);
    return append.call(this,node);
   };
   return popup;
  };
}

async function kernel(code){
 const result=await page.evaluate(async code=>{
  const kernel=window.jupyterapp.shell.currentWidget.sessionContext.session.kernel;
  const future=kernel.requestExecute({code,stop_on_error:true});let output='',error;
  future.onIOPub=message=>{
   if(message.header.msg_type==='stream')output+=message.content.text;
   if(message.header.msg_type==='error')error={name:message.content.ename,value:message.content.evalue,traceback:message.content.traceback};
  };
  const reply=await future.done;
  if(reply.content.status!=='ok'||error){
   const lines=output.split('\n').filter(line=>line.startsWith('MSV_CAPTURE_FAILURE '));
   let diagnostic={python_error_type:error?.name??reply.content.ename,reason:'unclassified'};
   if(lines.length){try{diagnostic=JSON.parse(lines.at(-1).slice('MSV_CAPTURE_FAILURE '.length));}catch{/* Preserve the native error. */}}
   return {failed:true,diagnostic,original:{reply:reply.content,error}};
  }
  const values=output.split('\n').filter(line=>line.startsWith('MSV_CAPTURE_JSON '));
  if(!values.length)throw new Error('The live kernel produced no explicit observation.');
  return {failed:false,value:JSON.parse(values.at(-1).slice('MSV_CAPTURE_JSON '.length))};
 },code);
 if(result.failed){report.kernel_failure=result.diagnostic;throw new Error(JSON.stringify(result.original));}
 return result.value;
}

async function rotate(target){
 await target.evaluate(()=>window.__captureControllers[0].setPanelMode('navigate',false));
 const handle=await target.evaluateHandle(()=>window.__captureControllers[0].plugin.canvas3dContext?.canvas);
 let start;
 try{
  const canvas=handle.asElement();assert.ok(canvas,'The receiving controller must own a canvas.');
  await canvas.scrollIntoViewIfNeeded();
  const rect=await canvas.boundingBox();assert.ok(rect);
  start={x:rect.x+rect.width*.55,y:rect.y+rect.height*.65};
  assert.ok(await canvas.evaluate((element,point)=>document.elementFromPoint(point.x,point.y)===element,start),
   'Rotation must hit the exposed molecular canvas.');
 }finally{await handle.dispose();}
 const before=await camera(target);
 await target.mouse.move(start.x,start.y);
 await target.mouse.down();await target.mouse.move(start.x+65,start.y+35,{steps:8});await target.mouse.up();
 await target.waitForFunction(before=>{
  const now=window.__captureControllers[0].getCameraSnapshot();return Math.max(...now.position.map((value,i)=>Math.abs(value-before.position[i])))>0.05;
 },before);
 return before;
}

async function openWork(target){
 // Establish the existing Studio navigation through its normal controller;
 // all file actions below use real visible controls and authenticated transport.
 await target.evaluate(()=>{const c=window.__captureControllers[0];c.setPanelMode('navigate',true);c.groupPanel.setExpanded(true);c.groupPanel.openSection('export');});
 const work=target.locator('[data-molsysviewer-work-files="true"]');await work.waitFor({state:'visible'});return work;
}

async function openCanvas(){
 await page.evaluate(()=>window.__captureControllers[0].groupPanel.setExpanded(false));
 const source=page.locator('[data-molsysviewer-canvas-output]').first();
 await source.getByRole('button',{name:'Show canvas controls',exact:true}).focus();await page.keyboard.press('Enter');
 const opened=page.waitForEvent('popup');await source.getByTitle('Open popup',{exact:true}).click();const popup=await opened;
 popup.on('pageerror',error=>report.page_errors.push({stage,message:error.message,stack:error.stack}));
 try{
  await popup.locator('#molsysviewer-loading').waitFor({state:'hidden'});
  await popup.waitForFunction(()=>window.__captureControllers?.[0]?.getStructureData()?.elementCount===62);
 }catch(error){
  // Keep this window's bounded state before its caller loses the failed result.
  // The original timeout stays authoritative; observation cannot repair it.
  report.popup_bootstrap_failure=await popup.evaluate(()=>{
   const c=window.__captureControllers?.[0],loading=document.getElementById('molsysviewer-loading');
   return {controller:!!c,closed:window.closed,hidden:document.hidden,focused:document.hasFocus(),
    loading_text:loading?.textContent?.slice(0,2048),loading_display:loading&&getComputedStyle(loading).display,
    panel_only:c?.isPanelOnly,disposed:c?.disposed,atoms:c?.getStructureData()?.elementCount,
    frame:c?.trajectory.getTrajectoryState().currentFrame,sync:c?.systemSyncState,
    native_updating:c?.plugin.state.data.behaviors.isUpdating.value,
    cells:c?.plugin.state.data.cells.size,
    canvases:[...document.querySelectorAll('canvas')].slice(0,4).map(canvas=>({width:canvas.width,height:canvas.height,connected:canvas.isConnected}))};
  }).catch(failure=>({observation_error:failure.name}));
  throw error;
 }
 return popup;
}

async function repliesSince(mark){
 return page.evaluate(mark=>window.__captureTraffic.slice(mark).filter(event=>event.event==='visual_state_snapshot'),mark);
}

async function restored(target,saved,kind,name,work){
 const before=await camera(target);await rotate(target);
 const perturbed=await camera(target);assert.ok(distance(perturbed,saved)>0.05,'Restore must start from another observed camera.');
 const drawMark=await target.evaluate(()=>window.__captureDraws.count);
 if(work){
  await work.getByRole('button',{name:'Restore file…',exact:true}).click();
  await work.getByRole('button',{name:'Confirm restore',exact:true}).click();
  await work.getByLabel('Path in Python session',{exact:true}).waitFor({state:'visible'});
  await target.waitForFunction(()=>{const input=document.querySelector('[data-molsysviewer-work-file-path]');return input&&!input.disabled;});
  assert.match(await work.locator('[data-molsysviewer-work-file-status]').innerText(),/Restored/);
 }else{
  await kernel(kind==='state'?`view.load_state(_output / ${JSON.stringify(name)}); print('MSV_CAPTURE_JSON '+json.dumps(True))`:`msv.load_session(_output / ${JSON.stringify(name)}, view=view); print('MSV_CAPTURE_JSON '+json.dumps(True))`);
 }
 await target.waitForFunction(expected=>{
  const now=window.__captureControllers[0].getCameraSnapshot();return Math.max(...['position','target','up'].flatMap(key=>now[key].map((value,i)=>Math.abs(value-expected[key][i]))))<1e-4;
 },saved).catch(async error=>{
  // Private bounded observations retain the failed predicate's actual state;
  // they never replace a camera request, result, assertion or deadline.
  report.restore_failure={expected:saved,observed:await target.evaluate(()=>{
   const c=window.__captureControllers[0];return {camera:c.getCameraSnapshot(),
    frame:c.trajectory.getTrajectoryState().currentFrame,frameToken:c.frameRequestToken,
    intentional:c.state.hasIntentionalViewpoint(),drawn:window.__captureDraws,
    cameraTrace:window.__captureCameraTrace};
  })};
  throw error;
 });
 await drawnCamera(target,drawMark,saved);
 report.strong_restore_cases++;
 return {before,perturbed};
}

async function receivePython(target,kind,origin){
 stage=`Python ${origin} ${kind}`;await rotate(target);
 const mark=await page.evaluate(()=>window.__captureTraffic.length);
 const name=`python-${origin}.${kind==='state'?'json':'msv'}`;
 const observation=await kernel(`print('MSV_CAPTURE_JSON '+json.dumps(await save_live(${JSON.stringify(name)},${JSON.stringify(kind)})))`);
 const replies=await repliesSince(mark);assert.equal(replies.length,1);assert.equal(replies[0].ok,true);
 assert.deepEqual(observation.state.view.camera,replies[0].snapshot);assert.equal(observation.state.view.structure_index,replies[0].structure_index);
 await restored(target,observation.state.view.camera,kind,name);
 report.records.push({origin,method:'Python',kind,request_id:replies[0].request_id,restore_perturbed:true});report.capture_restore_cases++;
}

async function receiveStudio(target,kind,origin){
 stage=`Studio ${origin} ${kind}`;await rotate(target);const work=await openWork(target);
 const name=`studio-${origin}.${kind==='state'?'json':'msv'}`,path=config.output+'/notebooks/'+name;
 await work.getByLabel('Work file format',{exact:true}).selectOption(kind);
 await work.getByLabel('Path in Python session',{exact:true}).fill(path);
 const mark=await page.evaluate(()=>window.__captureTraffic.length);
 await work.getByRole('button',{name:'Save file',exact:true}).click();
 await target.waitForFunction(()=>{const input=document.querySelector('[data-molsysviewer-work-file-path]');return input&&!input.disabled;});
 const status=await work.locator('[data-molsysviewer-work-file-status]').innerText();assert.match(status,/Saved/);
 const observation=await kernel(`print('MSV_CAPTURE_JSON '+json.dumps(inspect_file(${JSON.stringify(name)},${JSON.stringify(kind)})))`);
 const replies=await repliesSince(mark);assert.equal(replies.length,1);assert.equal(replies[0].ok,true);
 assert.deepEqual(observation.state.view.camera,replies[0].snapshot);assert.equal(observation.state.view.structure_index,replies[0].structure_index);
 await target.evaluate(()=>{window.__captureControllers[0].groupPanel.setExpanded(false);});
 await rotate(target);const other=await camera(target);assert.ok(distance(other,observation.state.view.camera)>0.05);
 await openWork(target);
 const drawMark=await target.evaluate(()=>window.__captureDraws.count);
 await work.getByRole('button',{name:'Restore file…',exact:true}).click();
 await work.getByRole('button',{name:'Confirm restore',exact:true}).click();
 await target.waitForFunction(()=>{const input=document.querySelector('[data-molsysviewer-work-file-path]');return input&&!input.disabled;});
 assert.match(await work.locator('[data-molsysviewer-work-file-status]').innerText(),/Restored/);
 await target.waitForFunction(expected=>{const now=window.__captureControllers[0].getCameraSnapshot();return Math.max(...['position','target','up'].flatMap(key=>now[key].map((value,i)=>Math.abs(value-expected[key][i]))))<1e-4;},observation.state.view.camera);
 await drawnCamera(target,drawMark,observation.state.view.camera);
 assert.equal(await work.getByLabel('Path in Python session',{exact:true}).inputValue(),path);
 report.records.push({origin,method:'Studio',kind,request_id:replies[0].request_id,restore_perturbed:true});report.capture_restore_cases++;report.strong_restore_cases++;report.studio_cases++;
}

async function delayedReply(work,kind){
 stage=kind==='cancel'?'cancel late reply':'autonomous capture deadline';
 const name=kind==='cancel'?'cancelled.json':'timed-out.json';
 await work.getByLabel('Work file format',{exact:true}).selectOption('state');
 await work.getByLabel('Path in Python session',{exact:true}).fill(config.output+'/notebooks/'+name);
 await page.evaluate(()=>{
  const model=window.__captureControllers[0].model,send=model.send.bind(model);
  window.__heldCapture=[];
  window.__releaseCapture=()=>{model.send=send;for(const event of window.__heldCapture.splice(0))send(event);};
  model.send=(event,...rest)=>{
   const body=event?.payload??event;
   if(body?.event==='visual_state_snapshot'){window.__heldCapture.push(event);return;}
   return send(event,...rest);
  };
 });
 const drawMark=await page.evaluate(()=>window.__captureDraws.count);
 await work.getByRole('button',{name:'Save file',exact:true}).click();
 try{await page.waitForFunction(()=>window.__heldCapture.length===1);}
 catch(error){
  // Observe the failed precondition without issuing a repair frame/camera,
  // fabricating a reply, or replacing its original error.
  report.delayed_capture_failure=await page.evaluate(()=>{
   const c=window.__captureControllers[0],frame=c.trajectory.getTrajectoryState().currentFrame;
   const canvas=c.plugin.canvas3dContext?.canvas;
   return {disposed:c.disposed,held_replies:window.__heldCapture.length,
    frame,playback:c.trajectory.getTrajectoryState(),sync:c.systemSyncState,
    updating:c.plugin.state.data.behaviors.isUpdating.value,
    trajectory:c.trajectory.isCaptureFrameReady(frame),box:c.boxDisplay.isFrameReady(frame),
    shapes:c.shapes.isFrameReady(frame),interactions:c.interactions.isFrameReady(frame),
    annotations:c.annotations.isGeometryCurrent(),movie:c.movie.isCaptureSafe,
    dynamic:{applied:c.dynamicRegionEvaluationAppliedFrame,inflight:c.dynamicRegionEvaluationInFlight,
     pending:c.dynamicRegionEvaluationPendingFrame,requests:[...c.dynamicRegionRequests]},
    canvas:{connected:canvas?.isConnected,visibility:canvas&&getComputedStyle(canvas).visibility,
     rect:canvas?.getBoundingClientRect().toJSON()},
    operations:window.__captureOperationTrace.slice(-40),protocol:window.__captureProtocolTraffic.slice(-40),
    moving_requests:window.__jupMovingWire?.requests.slice(-3),
    post_moving_draws:window.__postMovingReadiness?.draws,
    post_moving_initial:window.__postMovingReadiness?.initial,
    status:document.querySelector('[data-molsysviewer-work-file-status]')?.textContent};
  }).catch(failure=>({diagnostic_error:failure.name}));
  report.delayed_capture_failure.authority=await kernel("print('MSV_CAPTURE_JSON '+json.dumps(_moving['status']()))")
   .catch(failure=>({diagnostic_error:failure.name}));
  throw error;
 }
 const held=await page.evaluate(()=>window.__heldCapture[0]?.payload??window.__heldCapture[0]);
 assert.equal(held.ok,true,'The delayed reply must be a successful native capture, not an error envelope.');
 assert.equal(held.capture_version,2);
 assert.equal(held.playback.playing,false);
 await drawnCamera(page,drawMark,held.snapshot);
 report.delayed_captures??=[];
 report.delayed_captures.push({kind,request_id:held.request_id,structure_index:held.structure_index,
  capture_version:held.capture_version,ok:held.ok,playing:held.playback.playing,fresh_native_draw:true});
 assert.equal(await work.getByLabel('Path in Python session',{exact:true}).isDisabled(),true);
 if(kind==='cancel')await work.getByRole('button',{name:'Cancel save',exact:true}).click();
 // In the timeout case there is no kernel request or transport poll between
 // the pending Save and this UI verdict. The bound host timer must fire alone.
 await page.waitForFunction(()=>{const input=document.querySelector('[data-molsysviewer-work-file-path]');return input&&!input.disabled;});
 const status=await work.locator('[data-molsysviewer-work-file-status]').innerText();
 assert.match(status,kind==='cancel'?/cancelled/i:/timed?\s*out|request_timeout/i);
 await page.evaluate(()=>window.__releaseCapture());
 // A dirty project can still own its tab indicator. Require immediate save
 // retirement, then check that this exact independent handle drains too.
 const late=await kernel(`import asyncio
async def _observe_retirement(path):
    def snapshot():
        scheduled = set(view.widget._scheduled_callbacks)
        indicator = getattr(view._viewer, '_indicator_timer', None)
        return dict(exists=path.exists(), pending=len(view._work_file_saves._pending),
                    captures=len(view._frontend_requests._pending),
                    other=len(scheduled - {indicator}), indicator=indicator in scheduled)
    initial = current = snapshot()
    clean = dict(exists=False, pending=0, captures=0, other=0)
    async with asyncio.timeout(2):
        while current == dict(clean, indicator=True):
            await asyncio.sleep(0.02)
            current = snapshot()
    return dict(initial=initial, final=current)
print('MSV_CAPTURE_JSON '+json.dumps(await _observe_retirement(_output/${JSON.stringify(name)})))`);
 report.delayed_captures.at(-1).retirement=late;
 const empty={exists:false,pending:0,captures:0,other:0};
 const {indicator,...immediate}=late.initial;
 assert.equal(typeof indicator,'boolean');
 assert.deepEqual(immediate,empty);
 assert.deepEqual(late.final,{...empty,indicator:false});
 report[kind==='cancel'?'no_late_write_after_cancel':'no_late_write_after_timeout']=true;
}

try{
 const options={headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']};
 const timingGPU=['movie-timing','trajectory-timing'].includes(config.profile) && process.env.MOLSYSVIEWER_TIMING_VULKAN==='1';
 if(timingGPU || (config.profile==='addon-timing' && process.env.MOLSYSVIEWER_ADDON_VULKAN==='1')){
  options.args=['--enable-gpu','--use-gl=angle','--use-angle=vulkan','--enable-features=Vulkan',
   '--disable-vulkan-surface','--disable-software-rasterizer'];
 }
 if(config.profile==='cycles-linked' && process.env.MOLSYSVIEWER_LINKED_PHYSICAL_GPU==='1'){
  options.args=['--use-gl=angle','--use-angle=gl-egl','--disable-software-rasterizer'];
 }
 if(process.env.PW_CHROMIUM_BIN)options.executablePath=process.env.PW_CHROMIUM_BIN;
 browser=await chromium.launch(options);
 page=await browser.newPage({viewport:{width:1440,height:1100}});page.setDefaultTimeout(30000);
 let linked;
 let kernelTransport;
 if(config.profile==='cycles-linked'){
  linked=await import('./_jupyter_cycles_linked.mjs');
  kernelTransport=await linked.trackKernelTransport(page);
 }
 report.websocket_frames=[];
 page.on('websocket',socket=>{
  if(!new URL(socket.url()).pathname.endsWith('/channels'))return;
  const record=(direction,payload)=>{
   report.websocket_frames.push({direction,epoch_ms:Date.now(),bytes:Buffer.byteLength(payload)});
   if(report.websocket_frames.length>512)report.websocket_frames.shift();
  };
  socket.on('framesent',event=>record('send',event.payload));
  socket.on('framereceived',event=>record('recv',event.payload));
 });
 page.on('console',message=>{if(['error','warning'].includes(message.type())&&report.runtime_console.length<64)report.runtime_console.push({stage,type:message.type(),text:message.text().slice(0,2048)});});
 page.on('pageerror',error=>report.page_errors.push({stage,message:error.message,stack:error.stack}));await observeControllers(page);
 await page.goto(`http://127.0.0.1:${config.port}/lab/workspaces/capture-${Date.now()}/tree/capture.ipynb?token=${config.token}`,{waitUntil:'domcontentloaded'});
 const cell=page.locator('.jp-NotebookPanel:visible .jp-Cell').first();await cell.locator('.cm-content').waitFor();
 const no=page.getByRole('button',{name:'No',exact:true});if(await no.isVisible())await no.click();
 await page.waitForFunction(()=>window.jupyterapp?.shell.currentWidget?.sessionContext.session?.kernel);
 stage='plain-kernel baseline';await kernel("import json; print('MSV_CAPTURE_JSON '+json.dumps(True))");
 report.plain_kernel_page_errors=report.page_errors.length;
 if(config.profile==='movie-story'||config.profile==='movie-timing')stage='Movie story launch';
 if(config.profile==='cycles'||config.profile==='cycles-movie')stage='Cycles launch';
 await cell.locator('.cm-content').click();await page.getByRole('button',{name:/Run this cell and advance/}).click();
 if(config.profile==='addon-timing'){
  const {measureAddon}=await import('./_jupyter_addon_timing.mjs');
  stage='OpenCASTp timing';
  await measureAddon(page,kernel,config.output);
 }else if(config.profile==='scientific-timing'){
  const {measureScience}=await import('./_jupyter_scientific_timing.mjs');
  stage='Scientific timing';
  await measureScience(page,kernel,config.output);
 }else if(config.profile==='trajectory-timing'){
  const {measureTrajectory}=await import('./_jupyter_trajectory_timing.mjs');
  stage='Trajectory timing';
  await measureTrajectory(page,kernel,config.output);
 }else if(config.profile==='movie-story'||config.profile==='movie-timing'){
  await cell.locator('[data-molsysviewer-canvas-output] canvas').waitFor();
  await receiveJupyterMovieStory({browser,page,kernel,config,report,setStage:value=>{stage=value;}});
 }else if(config.profile==='cycles'){
  await cell.locator('[data-molsysviewer-canvas-output] canvas').waitFor();
  const {receiveJupyterCycles}=await import('./_jupyter_cycles.mjs');
  await receiveJupyterCycles({browser,page,kernel,config,report,setStage:value=>{stage=value;}});
 }else if(config.profile==='cycles-linked'){
  await cell.locator('[data-molsysviewer-canvas-output] canvas').first().waitFor();
  await linked.receiveLinkedCycles({page,kernel,config,report,transport:kernelTransport,setStage:value=>{stage=value;}});
 }else if(config.profile==='cycles-movie'){
  await cell.locator('[data-molsysviewer-canvas-output] canvas').waitFor();
  const {receiveJupyterCyclesMovie}=await import('./_jupyter_cycles_movie.mjs');
  await receiveJupyterCyclesMovie({page,kernel,config,report,setStage:value=>{stage=value;}});
 }else{
 await page.waitForFunction(()=>window.__captureControllers?.[0]?.getStructureData()?.elementCount===62);
 await observeDraws(page);
 await page.evaluate(()=>{
  window.__captureTraffic=[];window.__captureProtocolTraffic=[];window.__captureKernelErrors=[];window.__captureKernelMessages=[];
  const kernel=window.jupyterapp.shell.currentWidget.sessionContext.session.kernel;
  const recordKernel=(phase,message,direction)=>{
   const rows=window.__captureKernelMessages;
   rows.push({phase,direction,epoch_ms:Date.now(),monotonic_ms:performance.now(),
    type:message.header?.msg_type,id:message.header?.msg_id,parent:message.parent_header?.msg_id});
   if(rows.length>512)rows.shift();
  };
  kernel.iopubMessage.connect((_sender,message)=>recordKernel('processed-iopub',message,'recv'));
  kernel.anyMessage.connect((_sender,args)=>{
   recordKernel('wire',args.msg,args.direction);
   const content=args.msg?.content?.data?.content,data=content?.payload??content;
   if(args.msg?.header?.msg_type==='error'&&window.__captureKernelErrors.length<12)window.__captureKernelErrors.push({ename:args.msg.content.ename,evalue:args.msg.content.evalue});
   if(data?.event==='visual_state_snapshot')window.__captureTraffic.push(JSON.parse(JSON.stringify(data)));
   if(data?.event||data?.op){window.__captureProtocolTraffic.push({direction:args.direction,epoch_ms:Date.now(),monotonic_ms:performance.now(),
    event:data.event,op:data.op,action:data.action,request_id:data.request_id,revision:data.revision,generation:data.generation,
    target:data.target_endpoint_id,viewer:data.viewer_id,session:data.session_id,stream:data.stream_id});if(window.__captureProtocolTraffic.length>512)window.__captureProtocolTraffic.shift();}
  });
 });
 if(config.profile==='png'){
  stage='live PNG';
  const {receivePng}=await import('./_jupyter_png.mjs');
  await receivePng({page,kernel,report});
 }else if(config.profile==='scalar-properties'){
  const {receiveScales}=await import('./_jupyter_scalar_properties.mjs');
  await receiveScales({page,kernel,report,setStage:value=>{stage=value;}});
 }else if(config.profile==='frame-authority'){
  const {receiveFrameAuthority}=await import('./_jupyter_frame_authority.mjs');
  await receiveFrameAuthority({page,kernel,report,openCanvas,setStage:value=>{stage=value;}});
 }else if(config.profile==='movie'){
  await receiveJupyterMovie({page,kernel,config,report,openCanvas,rotate,camera,
   observePopupChildren:target=>target.evaluate(observePopupChildren),setStage:value=>{stage=value;}});
 }else{
 await receivePython(page,'state','notebook');await receivePython(page,'session','notebook');
 await receiveStudio(page,'state','notebook');await receiveStudio(page,'session','notebook');
 stage='canvas popup';const popup=await openCanvas();
 await observeDraws(popup);
 await receiveStudio(popup,'state','popup');await receiveStudio(popup,'session','popup');await popup.close();
 await page.bringToFront();
 await receiveJupyterMoving({page,kernel,config,report,openWork,openCanvas,setStage:value=>{stage=value;}});
 await page.evaluate(()=>{
  const c=window.__captureControllers[0];
  const read=()=>{
   const frame=c.trajectory.getTrajectoryState().currentFrame;
   return {ms:performance.now(),frame,disposed:c.disposed,playing:c.trajectory.getTrajectoryState().isPlaying,
    hidden:document.hidden,updating:c.plugin.state.data.behaviors.isUpdating.value,
    trajectory:c.trajectory.isCaptureFrameReady(frame),box:c.boxDisplay.isFrameReady(frame),shapes:c.shapes.isFrameReady(frame),
    interactions:c.interactions.isFrameReady(frame),annotations:c.annotations.isGeometryCurrent(),movie:c.movie.isCaptureSafe,
    dynamic:{applied:c.dynamicRegionEvaluationAppliedFrame,inflight:c.dynamicRegionEvaluationInFlight,
     pending:c.dynamicRegionEvaluationPendingFrame,requests:[...c.dynamicRegionRequests]},
    interaction_requests:[...c.interactions.requests].map(([id,row])=>[id,row.frame]),
    native_cells:c.plugin.state.data.cells.size,representations:c.plugin.canvas3d.reprCount.value};
  };
  const monitor=window.__postMovingReadiness={initial:read(),draws:[]};
  let replay=true;
  monitor.subscription=c.plugin.canvas3d.didDraw.subscribe(()=>{
   if(replay)return;
   monitor.draws.push(read());if(monitor.draws.length>32)monitor.draws.shift();
  });replay=false;
 });
 // Delay actual rendered replies, never supply fake camera/scientific data.
 await page.bringToFront();const work=await openWork(page);
 await delayedReply(work,'cancel');await delayedReply(work,'timeout');
 }
 }
 report.known_host_diagnostics=report.page_errors.filter(error=>error.message==='No active debugger session');
 report.unexpected_page_errors=report.page_errors.filter(error=>error.message!=='No active debugger session');
 assert.deepEqual(report.unexpected_page_errors,[]);report.outcome='passed';
}catch(error){report.outcome='failed';report.stage=stage;report.error_type=error?.name;report.error=String(error);report.stack=error?.stack;process.exitCode=1;await page?.screenshot({path:config.output+'/failure.png'}).catch(()=>{});}
finally{await page?.evaluate(()=>window.__postMovingReadiness?.subscription.unsubscribe()).catch(()=>{});await writeFile(config.output+'/observations.json',JSON.stringify(report,null,2));await browser?.close();console.log(JSON.stringify({outcome:report.outcome,stage,save_restore:report.capture_restore_cases,studio:report.studio_cases}));}
