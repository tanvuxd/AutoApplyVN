// Playwright exposes ordinary tabs as Page objects. Chromium exposes the transient
// extension action popup as a separate DevTools target.
const assert = require("node:assert/strict");
const { setTimeout: delay } = require("node:timers/promises");

async function checkPopupFill(page, popupUrl, enabled) {
  const browserSession = await page.context().browser().newBrowserCDPSession();
  let popup;
  const isPopup = target => target.type === "page" && target.url === popupUrl;
  try {
    await page.bringToFront();
    const extensionId = new URL(popupUrl).hostname;
    const tabs = await browserSession.send("Target.getTargets", { filter: [{ type: "tab" }] });
    const tab = tabs.targetInfos.find(target => target.url === page.url());
    assert(tab, "Fictional employer tab is open");
    const priorTargets = await browserSession.send("Target.getTargets");
    const priorPopups = new Set(priorTargets.targetInfos.filter(isPopup).map(target => target.targetId));
    await browserSession.send("Extensions.triggerAction", { id: extensionId, targetId: tab.targetId });
    for (let i = 0; i < 50 && !popup; i++) {
      const targets = await browserSession.send("Target.getTargets");
      popup = targets.targetInfos.find(target => isPopup(target) && !priorPopups.has(target.targetId));
      if (!popup) await delay(30);
    }
    assert(popup, "The real browser action opened its popup");
    const { sessionId } = await browserSession.send("Target.attachToTarget", { targetId: popup.targetId });
    let sequence = 0;
    async function send(method, params) {
      const id = ++sequence;
      return new Promise((resolve, reject) => {
        const timeout = setTimeout(() => fail(new Error("Browser popup command timed out: " + method)), 5000);
        function finish() {
          clearTimeout(timeout);
          browserSession.off("Target.receivedMessageFromTarget", receive);
        }
        function fail(error) {
          finish();
          reject(error);
        }
        const receive = event => {
          if (event.sessionId !== sessionId) return;
          const message = JSON.parse(event.message);
          if (message.id !== id) return;
          finish();
          if (message.error) reject(new Error(message.error.message));
          else resolve(message.result);
        };
        browserSession.on("Target.receivedMessageFromTarget", receive);
        browserSession.send("Target.sendMessageToTarget", {
          sessionId, message: JSON.stringify({ id, method, params }),
        }).catch(fail);
      });
    }
    let button;
    const selector = enabled ? "#fill:enabled" : "#fill:disabled";
    for (let i = 0; i < 50 && !button; i++) {
      const { result } = await send("Runtime.evaluate", {
        expression: "document.querySelector('#profile-summary')?.textContent.startsWith('Đã lưu ') && " +
          "document.querySelector(" + JSON.stringify(selector) + ")?.getBoundingClientRect().toJSON()",
        returnByValue: true,
      });
      button = result.value;
      if (!button) await delay(30);
    }
    assert(button, "The popup displayed Fill in the expected state for the active tab");
    if (!enabled) return;
    for (const type of ["mousePressed", "mouseReleased"]) {
      await send("Input.dispatchMouseEvent", {
        type, x: button.x + button.width / 2, y: button.y + button.height / 2,
        button: "left", clickCount: 1,
      });
    }
    let status;
    for (let i = 0; i < 50 && !status; i++) {
      const { result } = await send("Runtime.evaluate", {
        expression: "document.querySelector('#status')?.textContent",
        returnByValue: true,
      });
      status = result.value;
      if (!status) await delay(30);
    }
    assert(status, "The popup finished filling the active application tab");
  } finally {
    if (popup) {
      await browserSession.send("Target.closeTarget", { targetId: popup.targetId }).catch(() => {});
    }
    await browserSession.detach();
  }
}

module.exports = {
  clickPopupFill: (page, popupUrl) => checkPopupFill(page, popupUrl, true),
  expectPopupFillDisabled: (page, popupUrl) => checkPopupFill(page, popupUrl, false),
};
