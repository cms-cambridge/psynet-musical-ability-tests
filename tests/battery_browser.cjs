// Run against examples/battery with the pinned PsyNet source and its Playwright dependencies.
const assert = require("node:assert/strict");
const path = require("node:path");
const source = path.resolve(process.env.PSYNET_SOURCE);
const { chromium } = require(path.join(source, "node_modules/playwright"));
const h = require(path.join(source, "tests/playwright/psynetHarness"));

async function walk(page) {
  const prompt = page.locator("#prompt-text");
  const clip = page.locator("[data-music-clip]");
  const play = page.locator("[data-music-play]");
  async function click(button) {
    const uuid = await page.evaluate(() => window.pageUuid);
    await button.click();
    await h.waitForPageChange(page, uuid, 20000);
    await page.waitForFunction(() => !window.psynet?.answers?.queue?.length);
  }
  async function step(expected, choice, filename) {
    await h.waitForPromptContains(page, expected, 25000);
    await h.checkLayoutAndScreenshot(page, expected.replace(/\W+/g, "-"));
    const button = page.getByRole("button", {name: choice, exact: true});
    if (filename) {
      assert.match(await clip.getAttribute("src"), filename);
      assert.ok(!(await button.isVisible()) || !(await button.isEnabled()));
      await clip.evaluate(el => { el.playbackRate = 8; });
      // Most browsers autoplay after the gateway gesture. Some require a local gesture.
      await page.waitForFunction(() => {
        const el = document.querySelector("[data-music-clip]");
        return el && (!el.paused || el.ended || !document.querySelector("[data-music-play]").hidden);
      });
      if (await play.isVisible()) await play.click();
      await page.waitForFunction(() => {
        const el = document.querySelector("[data-music-clip]");
        if (el?.error) throw Error(el.currentSrc + ": " + el.error.message);
        return el?.ended;
      }, null, {timeout: 70000});
      assert.ok(await clip.evaluate(el => el.currentTime > 0 && (!el.videoWidth || el.videoHeight > 0)));
      if (await clip.evaluate(el => el.tagName === "VIDEO")) {
        assert.ok(await clip.evaluate(el => el.videoWidth > 0));
      }
      assert.ok(await play.isDisabled());
    }
    console.log(expected, choice);
    await click(button);
  }
  async function scored(choice, pattern) {
    await h.waitForPromptContains(page, "Question 1 out of", 25000);
    const current = await clip.getAttribute("src");
    await page.reload();
    await h.waitForPromptContains(page, "Question 1 out of", 25000);
    assert.equal(await clip.getAttribute("src"), current);
    const length = Number((await prompt.innerText()).match(/Question 1 out of (\d+)/)[1]);
    for (let i = 1; i <= length; i++) {
      await step(`Question ${i} out of ${length}`, choice, pattern);
    }
  }
  async function mistuningPractice(repeat) {
    await step("assesses your ability", "Continue");
    await step("in tune", "Continue", /\/training\/in-tune\.mp3$/);
    await step("out of tune", "Continue", /\/training\/out-of-tune\.mp3$/);
    await step("two versions", "Continue");
    await step("Which version", "First", /131-first-mistuned\.mp3$/);
    await step("Correct!", "Continue");
    await step("Which version", "First", /246-second-mistuned\.mp3$/);
    await step("Incorrect!", "Continue");
    await step("Go back", repeat ? "Go back" : "Continue");
  }
  await mistuningPractice(true);
  await mistuningPractice(false);
  await step("about to start", "Continue");
  await scored("First", /\/v1-1\/audio\/stim-\d+\.mp3$/);
  await step("completed the tuning", "Continue");
  await step("recognise the beat", "Next");
  await step("hear some examples", "Next");
  await step("the beat", "Next", /training1\.mp3$/);
  await step("the beat", "Next", /training2\.mp3$/);
  await step("two versions", "Next");
  await step("Example question 1/2", "First", /training3\.mp3$/);
  await step("Correct!", "Next");
  await step("Example question 2/2", "First", /training4\.mp3$/);
  await step("Incorrect.", "Next");
  await step("Go back", "Next");
  await step("about to start", "Next");
  await scored("Second", /\/audio\/[^/]+\.mp3$/);
  await step("completed the beat", "Next");

  await step("Pitch Imagery Arrow Task", "Next");
  await step("ascending major scale", "Next");
  await step("example context", "Next", /Scale_C_ton\.mp4$/);
  await step("arrows will", "Next");
  await step("example of arrows", "Next", /Example_Trial_sounded_arr\.mp4$/);
  await step("no tone", "Next");
  await step("Here is an example", "Next", /Example_Trial_all_arr\.mp4$/);
  await step("accuracy of your imagery", "Next");
  await step("example complete trial", "Match", /Example_Trial_complete\.mp4$/);
  await step("missing notes", "Next");
  await step("3 practice trials", "Next");
  for (const repeat of [true, false]) {
    for (let i = 1; i <= 3; i++) {
      await step("final tone match", "Match", new RegExp("Prac_Trial_Lvl" + i + "\\.mp4$"));
      await step(i === 2 ? "You answered incorrectly." : "You answered correctly!", "Next");
    }
    await step("examples again", repeat ? "Yes" : "No");
  }
  await step("proceed to the main test", "Next");
  await scored("Match", /\/\d[\d_]+\.mp4$/);
  await h.waitForPromptContains(page, "You finished the test!", 25000);
}

(async () => {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({viewport: {width: 1280, height: 720}});
    // Exercise the real click fallback for one example even on browsers allowing autoplay.
    await context.addInitScript(() => {
      const original = HTMLMediaElement.prototype.play;
      const denied = new WeakSet();
      HTMLMediaElement.prototype.play = function () {
        if (this.src.endsWith("/in-tune.mp3") && !denied.has(this)) {
          denied.add(this);
          return Promise.reject(new DOMException("Gesture required", "NotAllowedError"));
        }
        return original.call(this);
      };
    });
    const page = await h.beginExperiment(await context.newPage(), context, process.env.PSYNET_AD_URL);
    await h.completeInitialGateway(page);
    await walk(page);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
