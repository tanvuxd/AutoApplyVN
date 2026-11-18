const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const { once } = require("node:events");
const fs = require("node:fs/promises");
const { createServer } = require("node:http");
const os = require("node:os");
const path = require("node:path");
const { test } = require("node:test");
const { chromium } = require("playwright");
const { clickPopupFill } = require("./extension-action.cjs");

const repository = path.resolve(__dirname, "..");
const python = process.env.AUTOAPPLY_TEST_PYTHON || (process.platform === "win32" ? "python" : "python3");
const employer = "Công ty TNHH Dữ Liệu Mẫu";
const role = "Thực tập sinh Phân tích Dữ liệu";
const requisition = "VN-024";
const origin = "https://tuyendung.example.invalid";
const applicationUrl = origin + "/ung-tuyen/" + requisition;
const receiptId = "TB-VN-024";
const completionMonth = "2027-05";
const cvName = "CV-Nguyễn-Đặng-Ánh.txt";
const cvText = "Nguyễn Đặng Ánh\nỨng tuyển thực tập sinh phân tích dữ liệu\n";
const applicant = {
  legal_name: "Nguyễn Đặng Ánh",
  email: "anh@example.invalid",
  province_or_municipality: "Đà Nẵng",
};

const form = receiptUrl => `<!doctype html><html lang="vi">
<meta charset="utf-8"><title>${role}</title>
<h1>${role} · ${requisition}</h1>
<form id="application-form" method="post" enctype="multipart/form-data" action="${receiptUrl}">
  <label>Họ và tên <input name="candidate" required></label>
  <label>Địa chỉ email <input name="email" type="email" required></label>
  <label>Tỉnh hoặc thành phố <select name="province" required>
    <option value="">Chọn</option><option value="hanoi">Hà Nội</option>
    <option value="danang">Thành phố Đà Nẵng</option>
  </select></label>
  <label>Tình trạng sinh viên <select name="stage" required>
    <option value="">Chọn</option><option value="student">Đang học</option>
    <option value="graduated">Đã tốt nghiệp</option>
  </select></label>
  <label id="completion" hidden>Tháng dự kiến hoàn thành chương trình
    <input name="completion" type="month" disabled required>
  </label>
  <label>CV <input name="cv" type="file" accept=".txt" required></label>
  <button type="submit">Gửi hồ sơ</button>
</form>
<script>
  const stage = document.querySelector('[name="stage"]');
  const completion = document.querySelector('#completion');
  stage.addEventListener('change', () => {
    completion.hidden = stage.value !== 'student';
    completion.querySelector('input').disabled = completion.hidden;
  });
</script></html>`;

function runPython(args, expected = 0) {
  const result = spawnSync(python, ["-X", "utf8", ...args], {
    cwd: repository,
    encoding: "utf8",
    timeout: 15_000,
  });
  if (result.error) throw result.error;
  assert.equal(result.status, expected, result.stderr || result.stdout);
  return result.stdout || result.stderr;
}

async function readJson(file) {
  return JSON.parse(await fs.readFile(file, "utf8"));
}

async function writeJson(file, value) {
  await fs.writeFile(file, JSON.stringify(value, null, 2) + "\n", "utf8");
}

async function prepareRelease(workspace) {
  const packageScript = path.join(repository, "scripts", "package_skill.py");
  const installScript = path.join(repository, "scripts", "install.py");
  const skillArchive = path.join(workspace, "auto-vn-applications.zip");
  const extensionArchive = path.join(workspace, "browser-extension.zip");
  const extracted = path.join(workspace, "release");
  const project = path.join(workspace, "project");
  await fs.mkdir(project);

  runPython([packageScript, "--output", skillArchive]);
  runPython([packageScript, "--extension", "--output", extensionArchive]);
  for (const archive of [skillArchive, extensionArchive]) {
    runPython(["-m", "zipfile", "-e", archive, extracted]);
  }
  const { targets: [target] } = JSON.parse(runPython([
    installScript, "--agent", "codex", "--scope", "project", "--project-dir", project,
  ]));
  const installed = target.target;
  for (const file of ["SKILL.md", "scripts/application_tracker.py", "scripts/check_packet.py"]) {
    assert.deepEqual(
      await fs.readFile(path.join(installed, file)),
      await fs.readFile(path.join(extracted, "auto-vn-applications", file)),
      `Installer and skill ZIP agree on ${file}`,
    );
  }
  return { installed, extensionPath: path.join(extracted, "browser-extension") };
}

async function startReceiptServer(submissions) {
  const receiptPath = "/xac-nhan/" + requisition;
  const server = createServer(async (request, response) => {
    if (request.url !== receiptPath || request.method !== "POST") {
      response.writeHead(404).end();
      return;
    }
    try {
      const chunks = [];
      for await (const chunk of request) chunks.push(chunk);
      const formData = await new Response(Buffer.concat(chunks), {
        headers: { "Content-Type": request.headers["content-type"] },
      }).formData();
      const cv = formData.get("cv");
      submissions.push({
        name: formData.get("candidate"),
        email: formData.get("email"),
        province: formData.get("province"),
        stage: formData.get("stage"),
        completion: formData.get("completion"),
        cvName: cv.name,
        cvBytes: Buffer.from(await cv.arrayBuffer()),
      });
      response.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
      response.end(`<html lang="vi"><meta charset="utf-8">
        <h1>Đã nhận hồ sơ · ${role}</h1><p id="receipt">${receiptId}</p></html>`);
    } catch (error) {
      response.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
      response.end(error.message);
    }
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return { server, receiptUrl: `http://127.0.0.1:${server.address().port}${receiptPath}` };
}

async function registerPortal(context, receiptUrl) {
  await context.route(/^https?:\/\//, async route => {
    const request = route.request();
    if (request.url() === applicationUrl && request.method() === "GET") {
      return route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: form(receiptUrl) });
    }
    if (request.url() === receiptUrl && request.method() === "POST") return route.continue();
    return route.abort();
  });
}

test("Vietnamese application flows from the release packages to a tracked mock receipt", { timeout: 60_000 }, async t => {
  const tempBase = await fs.realpath(os.tmpdir());
  const workspace = await fs.mkdtemp(path.join(tempBase, "autoapply-vn-workflow-"));
  let context;
  let receiptServer;
  t.after(async () => {
    try {
      if (context) await context.close();
    } finally {
      if (receiptServer) await new Promise(resolve => receiptServer.close(resolve));
      const resolved = await fs.realpath(workspace);
      assert.equal(resolved, workspace);
      await fs.rm(resolved, { recursive: true, force: true, maxRetries: 3 });
    }
  });

  const { installed, extensionPath } = await prepareRelease(workspace);
  const dataDir = path.join(workspace, "hồ sơ ứng viên");
  const trackerPath = path.join(installed, "scripts", "application_tracker.py");
  const tracker = (command, ...args) => JSON.parse(runPython([trackerPath, command, "--directory", dataDir, ...args]));
  const trackerUpdate = (id, current, next, ...details) => [
    trackerPath, "update", "--directory", dataDir, "--id", id,
    "--expect-status", current, "--status", next, ...details,
  ];

  tracker("init");
  const add = ["add", "--employer", employer, "--program", role, "--intake", "2027-05",
    "--location", "Đà Nẵng", "--requisition-id", requisition, "--program-type", "internship",
    "--url", applicationUrl, "--public-url", applicationUrl];
  const { application: { id } } = tracker(...add);
  runPython(trackerUpdate(id, "shortlisted", "drafting"));

  const applicationDir = path.join(dataDir, "applications", id);
  await fs.mkdir(applicationDir, { recursive: true });
  const profilePath = path.join(dataDir, "profile.json");
  const packetPath = path.join(applicationDir, "packet.json");
  const cvPath = path.join(applicationDir, cvName);
  const profile = await readJson(path.join(installed, "assets", "profile.template.json"));
  Object.assign(profile.person, applicant);
  profile.education = [{ expected_completion_date: completionMonth }];
  profile.evidence = [{
    id: "ev-study", source: "Xác nhận của ứng viên giả lập",
    summary: "Đang học và dự kiến hoàn thành chương trình vào tháng 5/2027", verified: true,
  }];
  await writeJson(profilePath, profile);
  await fs.writeFile(cvPath, cvText, "utf8");

  const submissions = [];
  const { server, receiptUrl } = await startReceiptServer(submissions);
  receiptServer = server;
  context = await chromium.launchPersistentContext("", {
    headless: true,
    channel: process.env.AUTOAPPLY_BROWSER_CHANNEL || "chromium",
    ignoreDefaultArgs: ["--disable-extensions"],
    args: ["--enable-unsafe-extension-debugging"],
    serviceWorkers: "block",
  });
  context.setDefaultTimeout(7_000);
  const control = await context.browser().newBrowserCDPSession();
  const { id: extensionId } = await control.send("Extensions.loadUnpacked", { path: extensionPath });
  await control.detach();
  await registerPortal(context, receiptUrl);

  const popupUrl = `chrome-extension://${extensionId}/popup.html`;
  const settings = await context.newPage();
  await settings.goto(popupUrl);
  await settings.getByLabel("Chọn tệp profile.json").setInputFiles(profilePath);
  await settings.getByRole("status").filter({ hasText: "Đã lưu thông tin hồ sơ." }).waitFor();
  await settings.close();

  const page = await context.newPage();
  await page.goto(applicationUrl);
  assert.equal(await page.getByRole("heading", { level: 1 }).innerText(), role + " · " + requisition);
  await clickPopupFill(page, popupUrl);
  const values = () => page.locator("form").evaluate(formElement => {
    const fields = new FormData(formElement);
    return {
      name: fields.get("candidate"), email: fields.get("email"),
      province: fields.get("province"), cvName: fields.get("cv").name,
    };
  });
  await page.waitForFunction(() => document.querySelector('[name="province"]').value === "danang");
  const details = { name: applicant.legal_name, email: applicant.email, province: "danang" };
  assert.deepEqual(await values(), { ...details, cvName: "" });

  const completion = page.getByLabel("Tháng dự kiến hoàn thành chương trình");
  assert.equal(await completion.isVisible(), false);
  await page.getByLabel("Tình trạng sinh viên").selectOption("student");
  await completion.waitFor();
  await completion.fill(completionMonth);
  await page.getByLabel("CV", { exact: true }).setInputFiles(cvPath);
  assert.deepEqual(await values(), { ...details, cvName });
  assert.equal(await completion.inputValue(), completionMonth);
  assert.equal(submissions.length, 0, "Filling and reviewing made no submission");

  const packet = await readJson(path.join(installed, "assets", "packet.template.json"));
  packet.application_id = id;
  Object.assign(packet.opportunity, {
    employer, program: role, program_type: "internship", requisition_id: requisition,
    intake: "2027-05", location: "Đà Nẵng", application_language: "vi",
    discovery_urls: [applicationUrl], application_url: applicationUrl,
    live_state: "open", checked_at: new Date().toISOString(),
  });
  packet.eligibility = {
    status: "eligible",
    criteria: [{
      criterion: "Đang là sinh viên",
      verdict: "met", applicant_evidence_ids: ["ev-study"], source_url: applicationUrl,
    }],
  };
  packet.questions = [{
    id: "q-completion", prompt: await completion.evaluate(input => input.labels[0].textContent.trim()),
    kind: "factual", required: true, answer: completionMonth,
    max_words: null, max_characters: 7, evidence_ids: ["ev-study"], needs_user_input: false,
  }];
  packet.documents = [{ purpose: "CV", path: cvPath }];
  packet.blockers = [];
  packet.submission.channel = "portal";
  await writeJson(packetPath, packet);
  const checkPacket = [
    path.join(installed, "scripts", "check_packet.py"), packetPath, "--profile", profilePath,
  ];
  assert.equal(JSON.parse(runPython(checkPacket)).mechanically_ready, true);
  runPython(trackerUpdate(id, "drafting", "ready"));

  const checkSubmission = [...checkPacket, "--for-submission"];
  const incompleteReview = JSON.parse(runPython(checkSubmission, 1));
  assert.equal(incompleteReview.mechanically_ready, false);
  assert(incompleteReview.issues.some(issue => issue.code === "portal_review_missing"));

  Object.assign(packet.review, {
    portal_fields_inspected: true, uploads_verified: true, reviewed_at: new Date().toISOString(),
  });
  await writeJson(packetPath, packet);
  assert.equal(JSON.parse(runPython(checkSubmission)).mechanically_ready, true);
  runPython(trackerUpdate(id, "ready", "filled"));

  const claim = trackerUpdate(id, "filled", "submission-pending");
  const claimed = JSON.parse(runPython(claim)).application;
  assert.equal(claimed.status, "submission-pending");
  assert.match(runPython(claim, 2), /Expected filled but found submission-pending/);

  packet.submission.attempted_at = new Date().toISOString();
  await writeJson(packetPath, packet);
  await page.getByRole("button", { name: "Gửi hồ sơ" }).click();
  await page.waitForURL(receiptUrl);
  const receiptHeading = await page.getByRole("heading", { name: "Đã nhận hồ sơ · " + role }).innerText();
  const observedReceipt = await page.locator("#receipt").innerText();
  assert.equal(observedReceipt, receiptId);
  assert.deepEqual(submissions, [{
    ...details, stage: "student", completion: completionMonth, cvName, cvBytes: Buffer.from(cvText),
  }]);

  const confirmation = receiptHeading + " (" + observedReceipt + ")";
  const receiptFile = path.join(applicationDir, "confirmation.txt");
  await fs.writeFile(receiptFile, confirmation, "utf8");
  Object.assign(packet.submission, {
    delivery_state: "employer-confirmed", confirmation_text: confirmation,
    confirmation_reference: observedReceipt, evidence_url_or_local_path: receiptFile,
  });
  await writeJson(packetPath, packet);
  runPython(trackerUpdate(id, "submission-pending", "submitted", "--confirmation", confirmation,
    "--evidence-url", page.url()));

  const duplicate = tracker(...add);
  assert.equal(duplicate.duplicate, true);
  assert.equal(duplicate.application.id, id);
  assert.match(runPython(trackerUpdate(id, "submitted", "submission-pending"), 2), /cannot be reset/i);
  const { applications: [stored, unexpected] } = tracker("list");
  assert.equal(unexpected, undefined);
  assert.equal(stored.id, id);
  assert.equal(stored.status, "submitted");
  assert.equal(stored.confirmation, confirmation);
  assert.equal(stored.evidence_url, receiptUrl);
  assert.equal((await readJson(packetPath)).submission.confirmation_reference, receiptId);
  assert.equal(submissions.length, 1, "The mock employer received exactly one application");
});
