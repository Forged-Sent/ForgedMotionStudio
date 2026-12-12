// Browser-only fault probes. trackResources must be installed before navigation.
import assert from 'node:assert/strict';

export async function holdImage(page, start) {
  await page.evaluate(() => {
    const create = window.createImageBitmap;
    window.createImageBitmap = async (...args) => {
      window.createImageBitmap = create;
      const image = await create(...args);
      await new Promise(resolve => { window.resumeStudioImage = resolve; });
      return image;
    };
  });
  await start();
  await page.waitForFunction(() => typeof window.resumeStudioImage === 'function');
  return () => page.evaluate(() => {
    window.resumeStudioImage();
    delete window.resumeStudioImage;
  });
}

// Keep the page inspectable through terminal cleanup. Finishing a delayed
// parse or dispatching a resize must not allocate another renderer.
export async function checkTeardown(page, resume) {
  const before = await page.evaluate(() => {
    window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:false}));
    return {...resourceTotals.created};
  });
  await resume?.();
  await page.waitForFunction(() => !live.ImageBitmap && !live.ObjectURL);
  const after = await page.evaluate(async () => {
    window.dispatchEvent(new Event('resize'));
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    return {live:{...live}, totals:resourceTotals,
      ready:!!(window.fms?.ready || window.exerciseReview || window.curlReview),
      video:!!document.querySelector('video')?.getAttribute('src')};
  });
  assert.equal(after.ready,false);
  assert.equal(after.video,false);
  const {created,released,invalidated} = after.totals;
  for (const [kind,count] of Object.entries(after.live)) {
    assert.equal(count,0,kind);
    assert.equal(created[kind],released[kind]+invalidated[kind],kind);
    if (!['ImageBitmap','ObjectURL'].includes(kind)) assert.equal(created[kind],before[kind],kind);
  }
  return after;
}

export async function interrupt(canvas, restore) {
  await canvas.evaluate((node, restore) => new Promise((resolve, reject) => {
    const gl = node.getContext('webgl2');
    const event = restore ? 'webglcontextrestored' : 'webglcontextlost';
    const timer = setTimeout(() => reject(Error('Missing ' + event)), 10000);
    node.addEventListener(event, e => {
      clearTimeout(timer);
      if (!e.isTrusted || gl.isContextLost() === restore) reject(Error('Expected a real ' + event));
      else resolve();
    }, {once:true});
    if (restore) window.lossTest.restoreContext();
    else {
      window.lossTest = gl.getExtension('WEBGL_lose_context');
      window.lossTest.loseContext();
    }
  }), restore);
}
