(() => {
  const el = (id) => document.getElementById(id);
  const status = el("status"),
    fill = el("fill"),
    remove = el("forget"),
    file = el("profile-file");
  let tab;
  const secureTab = () => tab?.id && /^https:\/\//i.test(tab.url || "");
  async function refresh() {
    const { confirmedFields = {} } = await chrome.storage.local.get("confirmedFields");
    const count = Object.keys(confirmedFields).length;
    el("profile-summary").textContent = count
      ? "Đã lưu " + count + " trường thông tin."
      : "Chưa có hồ sơ đã lưu.";
    remove.disabled = !count;
    fill.disabled = !(count && secureTab());
  }
  async function start() {
    [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    el("site").textContent = secureTab()
      ? new URL(tab.url).hostname
      : "Mở biểu mẫu ứng tuyển trong một thẻ HTTPS.";
    await refresh();
  }
  start().catch(() => {
    status.textContent = "Không thể đọc hồ sơ hoặc thẻ đang mở.";
  });
  file.addEventListener("change", async () => {
    try {
      const selected = file.files[0];
      if (!selected) return;
      const source = (await selected.text()).replace(/^\uFEFF/, "");
      const fields = globalThis.AutoApplyProfile.fromProfile(JSON.parse(source));
      if (!Object.keys(fields).length)
        throw new Error("Hồ sơ chưa có thông tin liên hệ hoặc học vấn mà tiện ích hỗ trợ.");
      await chrome.storage.local.set({ confirmedFields: fields });
      status.textContent = "Đã lưu thông tin hồ sơ.";
      await refresh();
    } catch (error) {
      status.textContent =
        error instanceof SyntaxError ? "Không đọc được tệp JSON." : error.message;
    } finally {
      file.value = "";
    }
  });
  remove.addEventListener("click", async () => {
    try {
      await chrome.storage.local.remove("confirmedFields");
      await refresh();
      status.textContent = "Đã xóa thông tin hồ sơ khỏi trình duyệt.";
    } catch {
      status.textContent = "Không thể xóa thông tin hồ sơ. Hãy thử lại.";
    }
  });
  fill.addEventListener("click", async (event) => {
    if (!event.isTrusted || !secureTab()) return;
    fill.disabled = true;
    try {
      const { confirmedFields } = await chrome.storage.local.get("confirmedFields");
      if (!confirmedFields || !Object.keys(confirmedFields).length) {
        status.textContent = "Hãy chọn tệp hồ sơ trước khi điền.";
        return;
      }
      const target = { tabId: tab.id };
      await chrome.scripting.executeScript({ target, files: ["platforms.js", "fill.js"] });
      const results = await chrome.scripting.executeScript({
        target,
        args: [tab.url, confirmedFields],
        func: async (url, fields) => {
          if (location.href !== url) return "Trang đã thay đổi. Hãy mở lại tiện ích trên biểu mẫu.";
          const result = await globalThis.AutoApplyFill.run(fields);
          return globalThis.AutoApplyFill.describe(result);
        },
      });
      status.textContent = results[0]?.result || "Trang đã thay đổi. Hãy kiểm tra biểu mẫu rồi thử lại.";
    } catch {
      status.textContent =
        "Không truy cập được biểu mẫu. Hãy mở trực tiếp biểu mẫu của nhà tuyển dụng rồi thử lại.";
    } finally {
      await refresh();
    }
  });
})();
