import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

/** Actual anywidget traffic only: hold/release real requests, never supply science. */
export async function receiveJupyterMoving({page,kernel,config,report,openWork,openCanvas,setStage}) {
 setStage('moving setup');
 const json=expression=>`print('MSV_CAPTURE_JSON '+json.dumps(${expression}))`;
 let harness;
 try{harness=await readFile(config.viewer_root+'/molsysviewer/js/tests/e2e/harness.bundle.js','utf8');}
 catch(error){
  // Keep the original exception private; only this exact preparation boundary
  // may emit the closed public code. Never export paths or arbitrary messages.
  if(error?.code==='ENOENT')report.failure_code='moving_harness_missing';
  throw error;
 }
 let popup;
 report.moving_cases=[];
 await page.evaluate(()=>{
  const model=window.__captureControllers[0].model;
  const trace=window.__jupMovingPreparation=[];
  model.on('msg:custom',(event,buffers)=>{
   const body=event?.payload??event;
   trace.push({op:body?.op,event:body?.event,action:body?.action,generation:body?.generation,
    target:body?.target_endpoint_id,buffers:buffers?.length??0});
   if(trace.length>128)trace.shift();
  });
 });
 await kernel(`import runpy\n_moving=runpy.run_path(${JSON.stringify(config.viewer_root+'/tests/_jupyter_moving_capture.py')})['configure'](view,_output,${JSON.stringify(config.viewer_root)})\n${json('True')}`);
 await page.addScriptTag({content:harness});
 await page.evaluate(()=>{
  const c=window.__captureControllers[0],model=c.model,send=model.send;
  const wire=window.__jupMovingWire={holding:false,held:[],queries:[],requests:[],replies:[],target:null};
  wire.release=()=>{wire.holding=false;for(const [event,rest] of wire.held.splice(0))send.call(model,event,...rest);};
  wire.releaseObserved=target=>{
   const active=target.__jupMoving?.active;
   if(!wire.holding||wire.target!==target||!active||active.changes.length<2)return;
   active.released={held_real_queries:wire.held.length,released_after_ms:performance.now()-active.received_at_ms,
    held_owners:[...new Set(wire.held.map(([event])=>(event?.payload??event)._query_endpoint_id))],
    requests:wire.requests.slice(wire.mark.requests),early_reply:wire.replies.length!==wire.mark.replies,
    frame_changes_after_request:[...active.changes]};
   wire.release();
  };
  model.send=function(event,...rest){
   const body=event?.payload??event;
   if(['request_dynamic_region_evaluation','request_interaction_frame'].includes(body?.event)){
    wire.queries.push(JSON.parse(JSON.stringify(body)));
    if(wire.queries.length>256)wire.queries.shift();
    if(wire.holding&&body._query_endpoint_id===wire.holdingOwner&&body.event==='request_dynamic_region_evaluation'){
     wire.held.push([event,rest]);return;
    }
   }
   if(body?.event==='visual_state_snapshot')wire.replies.push(JSON.parse(JSON.stringify(body)));
   return send.call(this,event,...rest);
  };
  const incoming=event=>{
   const body=event?.payload??event;
   if(body?.op!=='request_visual_state'||body.capture_version!==2)return;
   wire.requests.push(JSON.parse(JSON.stringify(body)));
   const target=wire.target?.__jupMoving;
   if(target)target.active={request_id:body.request_id,received_at_ms:performance.now(),
    lastFrame:wire.target.__captureControllers[0].trajectory.getTrajectoryState().currentFrame,changes:[],frame_times:[]};
  };
  model.on('msg:custom',incoming);
  wire.dispose=()=>{wire.release();model.send=send;model.off('msg:custom',incoming);};
 });
 async function observe(target){
  if(target!==page)await target.addScriptTag({content:harness});
  assert.equal(await target.evaluate(()=>typeof window.Harness?.inspectMovingCaptureDraw),'function',
   'The independent native-draw inspector must load before observing captures.');
  await target.evaluate(()=>{
   const c=window.__captureControllers[0],p=window.__jupMoving={draws:[],frames:[],active:null,readiness:[],captureStarts:[]};
   const renderClock=()=>{
    const animation=c.plugin.animationLoop,canvas=c.plugin.canvas3d,element=c.plugin.canvas3dContext?.canvas;
    return {ms:performance.now(),animating:animation.isAnimating,lastTick:animation.lastTickT,
     drawTime:canvas.didDraw.value,contextLost:canvas.webgl.isContextLost,drawNotifications:canvas.notifyDidDraw,
     width:element?.width,height:element?.height,visibility:document.visibilityState};
   };
   const prepare=c.prepareMovingVisualCapture;
   c.prepareMovingVisualCapture=function(...args){
    p.captureStarts.push({frame:c.trajectory.getTrajectoryState().currentFrame,...renderClock()});
    return prepare.apply(this,args);
   };
   p.renderClock=renderClock;
   p.releaseFrames=c.onTrajectoryState(state=>{
    if(p.frames.at(-1)!==state.currentFrame)p.frames.push(state.currentFrame);
    if(p.frames.length>64)p.frames.shift();
    if(p.active&&p.active.lastFrame!==state.currentFrame){
     p.active.lastFrame=state.currentFrame;p.active.changes.push(state.currentFrame);
     p.active.frame_times.push({frame:state.currentFrame,epoch_ms:performance.timeOrigin+performance.now()});
     const authority=window.__jupMovingWire?window:window.opener;
     authority.__jupMovingWire.releaseObserved(window);
    }
   });
   let replay=true;
   p.subscription=c.plugin.canvas3d.didDraw.subscribe(()=>{
    if(replay)return;
    const frame=c.trajectory.getTrajectoryState().currentFrame;
    p.readiness.push({ms:performance.now(),frame,updating:c.plugin.state.data.behaviors.isUpdating.value,
     trajectory:c.trajectory.isCaptureFrameReady(frame),box:c.boxDisplay.isFrameReady(frame),shapes:c.shapes.isFrameReady(frame),
     interactions:c.interactions.isFrameReady(frame),annotations:c.annotations.isGeometryCurrent(),movie:c.movie.isCaptureSafe,
     dynamic:{applied:c.dynamicRegionEvaluationAppliedFrame,inflight:c.dynamicRegionEvaluationInFlight,pending:c.dynamicRegionEvaluationPendingFrame}});
    if(p.readiness.length>96)p.readiness.shift();
    const draw=window.Harness.inspectMovingCaptureDraw(c);
    if(draw)p.draws.push(draw);
    if(p.draws.length>128)p.draws.shift();
   });replay=false;
   p.dispose=()=>{p.releaseFrames();p.subscription.unsubscribe();c.prepareMovingVisualCapture=prepare;};
  });
 }
 async function capture(target,kind,origin,method,scenario='delayed'){
  setStage(`Moving ${scenario==='default'?'default ':''}${method} ${origin} ${kind}`);
  const name=`moving-${scenario}-${method.toLowerCase()}-${origin}.${kind==='state'?'json':'msv'}`;
  const work=await openWork(target);
  await work.getByLabel('Work file format',{exact:true}).selectOption(kind);
  await work.getByLabel('Path in Python session',{exact:true}).fill(config.output+'/notebooks/'+name);
  const before=await kernel(json("_moving['status']()"));assert.equal(before.playing,true);
  const owner=await target.evaluate(()=>window.molsysviewer_popup_channel?.popupEndpointId??`widget-host:${window.__captureControllers[0].model.get('runtime_session_id')}`);
  const mark=await page.evaluate(({origin,owner,scenario})=>{
   const wire=window.__jupMovingWire;
   wire.target=origin==='notebook'?window:window.__capturePopups.at(-1);
   wire.target.__jupMoving.active=null;
   wire.holding=scenario==='delayed';
   wire.holdingOwner=owner;
   wire.mark={replies:wire.replies.length,requests:wire.requests.length};return wire.mark;
  },{origin,owner,scenario});
  if(scenario==='delayed')await page.waitForFunction(()=>window.__jupMovingWire.held.length>0);
  let pending;
  if(method==='Studio')await work.getByRole('button',{name:'Save file',exact:true}).click();
  else{
   pending=kernel(json(`await _moving['save'](${JSON.stringify(name)},${JSON.stringify(kind)}${scenario==='delayed'?',10':''})`));
   void pending.catch(()=>{}); // Observe early rejection; the original is awaited below.
  }
  // Do not submit another kernel execute while the real async save is awaiting
  // comm traffic. The live browser observes/replays the actual scientific events.
  try{
   if(pending)await pending;
   else{
    await target.waitForFunction(()=>{const input=document.querySelector('[data-molsysviewer-work-file-path]');return input&&!input.disabled;});
    assert.match(await work.locator('[data-molsysviewer-work-file-status]').innerText(),/Saved/);
   }
   const held=await target.evaluate(()=>window.__jupMoving.active?.released);
   if(scenario==='delayed'){
    assert.ok(held&&held.held_real_queries>0);assert.equal(held.early_reply,false);
    assert.equal(held.frame_changes_after_request.length,2);assert.deepEqual(held.held_owners,[owner]);
   }else assert.equal(held,undefined,'default receiving must not withhold scientific requests');
   const requests=await page.evaluate(mark=>window.__jupMovingWire.requests.slice(mark.requests),mark);
   assert.equal(requests.length,1);
   assert.equal(requests[0].target_endpoint_id,origin==='notebook'?undefined:owner);
   const requestedTimeout=requests[0].capture_timeout_ms;
   assert.ok(requestedTimeout>0&&requestedTimeout<=(scenario==='default'?5000:10000));
   if(scenario==='delayed')assert.ok(requestedTimeout>5000,'adversarial delay must have an explicit budget');
   const replies=await page.evaluate(mark=>window.__jupMovingWire.replies.slice(mark.replies),mark);
   assert.equal(replies.length,1);const reply=replies[0];assert.equal(reply.ok,true);assert.equal(reply.capture_version,2);
   assert.equal(reply.request_id,requests[0].request_id);
   const actual=await target.evaluate(reply=>{
    const p=window.__jupMoving;
    const draw=p.draws.findLast(d=>JSON.stringify(d.snapshot)===JSON.stringify(reply.snapshot)&&d.structure_index===reply.structure_index);
    return {draw,changes:p.active.changes};
   },reply);
   assert.ok(actual.draw,'The saved snapshot must match a real completed native draw.');
   const verified=await kernel(json(`_moving['inspect'](${JSON.stringify(name)},${JSON.stringify(kind)},json.loads(${JSON.stringify(JSON.stringify(actual.draw))}))`));
   assert.ok(verified.heartbeat>before.heartbeat);assert.equal(verified.pending_saves,0);assert.equal(verified.pending_captures,0);
   report.moving_cases.push({origin,method,kind,scenario,request_id:reply.request_id,...verified,
    uses_public_default:scenario==='default',requested_timeout_ms:requestedTimeout,
    held_real_queries:held?.held_real_queries??0,held_query_owners:held?.held_owners??[],
    held_release_after_ms:held?.released_after_ms??0,frame_changes_after_request:held?.frame_changes_after_request??actual.changes,native_draw:actual.draw});
   report.moving_capture_cases=report.moving_cases.length;
  }finally{
   await page.evaluate(()=>window.__jupMovingWire.release());
   if(pending)await pending.catch(()=>{});
  }
 }
 try{
  await observe(page);
  await kernel(json("_moving['start']()"));
  await page.waitForFunction(()=>window.__jupMoving.frames.length>=3);
  for(const kind of ['state','session'])await capture(page,kind,'notebook','Python','default');
  for(const kind of ['state','session'])for(const method of ['Studio','Python'])await capture(page,kind,'notebook',method);
  setStage('moving popup');popup=await openCanvas();await observe(popup);
  await popup.waitForFunction(()=>window.__jupMoving.frames.length>=3);
  for(const kind of ['state','session'])await capture(popup,kind,'popup','Studio');
  report.moving_transport=await page.evaluate(()=>({queries:window.__jupMovingWire.queries,requests:window.__jupMovingWire.requests,replies:window.__jupMovingWire.replies}));
 }catch(error){
  report.moving_failure=await page.evaluate(()=>{
   const c=window.__captureControllers[0],p=window.__jupMoving,wire=window.__jupMovingWire;
   const canvas=c.plugin.canvas3dContext?.canvas;
   const frame=c.trajectory.getTrajectoryState().currentFrame;
   const observed={frame,disposed:c.disposed,hidden:document.hidden,updating:c.plugin.state.data.behaviors.isUpdating.value,
    trajectory:c.trajectory.isCaptureFrameReady(frame),box:c.boxDisplay.isFrameReady(frame),shapes:c.shapes.isFrameReady(frame),
    interactions:c.interactions.isFrameReady(frame),annotations:c.annotations.isGeometryCurrent(),movie:c.movie.isCaptureSafe,
    dynamic_applied:c.dynamicRegionEvaluationAppliedFrame,dynamic_pending:c.dynamicRegionEvaluationPendingFrame,
    dynamic_inflight:c.dynamicRegionEvaluationInFlight,dynamic_requests:c.dynamicRegionRequests.size,
    interaction_requests:c.interactions.requests.size,requests:wire.requests.length,replies:wire.replies.length,
    held_queries:wire.held.length,draws:p?.draws.length};
   return {observed,frames:p?.frames,active:p?.active,draws:p?.draws.slice(-2),readiness:p?.readiness,captureStarts:p?.captureStarts,renderClock:p?.renderClock(),preparation:window.__jupMovingPreparation,operations:window.__captureOperationTrace,protocol:window.__captureProtocolTraffic,kernel_errors:window.__captureKernelErrors,
    playback:c.trajectory.getTrajectoryState(),sync:c.systemSyncState,
    canvas:{connected:canvas?.isConnected,visibility:canvas&&getComputedStyle(canvas).visibility,rect:canvas?.getBoundingClientRect().toJSON()},
    queries:wire.queries.slice(-12),requests:wire.requests.slice(-4),replies:wire.replies.slice(-4)};
  }).catch(failure=>({diagnostic_error:failure.name}));
  report.moving_failure.authority=await kernel(json("_moving['status']()")).catch(failure=>({diagnostic_error:failure.name}));
  if(popup)report.moving_failure.popup=await popup.evaluate(()=>({
   active:window.__jupMoving?.active,frames:window.__jupMoving?.frames,readiness:window.__jupMoving?.readiness,
   draws:window.__jupMoving?.draws,
   captureStarts:window.__jupMoving?.captureStarts,renderClock:window.__jupMoving?.renderClock(),playback:window.__captureControllers[0].trajectory.getTrajectoryState(),
   capture_target_matches:window.opener.__jupMovingWire.target===window,
  })).catch(failure=>({diagnostic_error:failure.name}));
  throw error;
 }finally{
  await kernel(json("await _moving['stop']()"));
  await page.evaluate(()=>{window.__jupMovingWire.dispose();window.__jupMoving?.dispose();});
  if(popup){await popup.evaluate(()=>window.__jupMoving?.dispose()).catch(()=>{});await popup.close();}
 }
}
