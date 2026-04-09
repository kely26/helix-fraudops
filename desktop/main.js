const { app, BrowserWindow, dialog } = require("electron/main");
const { shell } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");
const net = require("node:net");

const repoRoot = path.resolve(__dirname, "..");
const backendDir = path.join(repoRoot, "backend");
const frontendDir = path.join(repoRoot, "frontend");
const desktopDataDir = path.join(repoRoot, ".desktop-runtime");
const desktopDatabasePath = path.join(desktopDataDir, "helix_desktop.db");
const desktopFrontendBuildDir = path.join(frontendDir, ".next-desktop");

const FRONTEND_PORT = 3410;
const BACKEND_PORT = 8410;
const FRONTEND_URL = `http://127.0.0.1:${FRONTEND_PORT}/login`;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}/api/v1`;

/** @type {import("node:child_process").ChildProcess[]} */
const managedProcesses = [];
let mainWindow = null;
let shuttingDown = false;
const hasSingleInstanceLock = app.requestSingleInstanceLock();

if (!hasSingleInstanceLock) {
  app.quit();
}

function resolvePythonCommand() {
  const candidates = [
    path.join(backendDir, ".venv", "bin", "python"),
    path.join(repoRoot, ".venv", "bin", "python"),
    "python3"
  ];

  return candidates.find((candidate) => candidate === "python3" || fs.existsSync(candidate)) ?? "python3";
}

function resolveNpmCommand() {
  const candidates = ["/usr/bin/npm", "/usr/local/bin/npm", "npm"];
  return candidates.find((candidate) => candidate === "npm" || fs.existsSync(candidate)) ?? "npm";
}

function ensureDesktopDataDir() {
  fs.mkdirSync(desktopDataDir, { recursive: true });
}

function commonEnvironment() {
  ensureDesktopDataDir();
  return {
    ...process.env,
    HELIX_DESKTOP_MODE: "true",
    ENVIRONMENT: "development",
    PROJECT_NAME: "Helix FraudOps Desktop",
    API_BASE_URL: `http://127.0.0.1:${BACKEND_PORT}`,
    FRONTEND_BASE_URL: `http://127.0.0.1:${FRONTEND_PORT}`,
    DATABASE_URL: `sqlite:///${desktopDatabasePath}`,
    ASYNC_TASKS_EAGER: "true",
    REDIS_URL: "redis://localhost:6379/0",
    CELERY_BROKER_URL: "redis://localhost:6379/1",
    CELERY_RESULT_BACKEND: "redis://localhost:6379/2",
    BACKEND_INTERNAL_URL: BACKEND_URL,
    NEXT_PUBLIC_API_BASE_URL: BACKEND_URL,
    NEXT_PUBLIC_BACKEND_WS_URL: `ws://127.0.0.1:${BACKEND_PORT}/api/v1/realtime/alerts/ws`,
    TRUSTED_HOSTS: "127.0.0.1,localhost,testserver",
    WATCHFILES_FORCE_POLLING: "true",
    CHOKIDAR_USEPOLLING: "true",
    NEXT_TELEMETRY_DISABLED: "1"
  };
}

function spawnManagedProcess(label, command, args, options = {}) {
  const child = spawn(command, args, {
    cwd: options.cwd ?? repoRoot,
    env: options.env ?? commonEnvironment(),
    stdio: ["ignore", "pipe", "pipe"]
  });

  managedProcesses.push(child);

  child.stdout?.on("data", (chunk) => {
    process.stdout.write(`[${label}] ${chunk}`);
  });

  child.stderr?.on("data", (chunk) => {
    process.stderr.write(`[${label}] ${chunk}`);
  });

  child.on("exit", (code, signal) => {
    if (!shuttingDown && code !== 0 && signal !== "SIGTERM") {
      dialog.showErrorBox(
        "Helix Desktop Service Stopped",
        `${label} exited unexpectedly.\nExit code: ${code ?? "unknown"}`
      );
    }
  });

  child.on("error", (error) => {
    dialog.showErrorBox(
      "Helix Desktop Service Failed",
      `${label} could not be started.\n${error.message}`
    );
  });

  return child;
}

function waitForUrl(url, timeoutMs = 120000) {
  const start = Date.now();

  return new Promise((resolve, reject) => {
    const tryRequest = () => {
      const request = http.get(url, (response) => {
        response.resume();
        if ((response.statusCode ?? 500) < 500) {
          resolve();
          return;
        }

        if (Date.now() - start > timeoutMs) {
          reject(new Error(`Timed out waiting for ${url}`));
          return;
        }

        setTimeout(tryRequest, 1000);
      });

      request.on("error", () => {
        if (Date.now() - start > timeoutMs) {
          reject(new Error(`Timed out waiting for ${url}`));
          return;
        }
        setTimeout(tryRequest, 1000);
      });
    };

    tryRequest();
  });
}

function urlIsHealthy(url, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const request = http.get(url, (response) => {
      response.resume();
      resolve((response.statusCode ?? 500) < 500);
    });
    request.setTimeout(timeoutMs, () => {
      request.destroy();
      resolve(false);
    });
    request.on("error", () => resolve(false));
  });
}

function portIsListening(port, host = "127.0.0.1", timeoutMs = 1500) {
  return new Promise((resolve) => {
    const socket = new net.Socket();
    let settled = false;

    const finish = (value) => {
      if (!settled) {
        settled = true;
        socket.destroy();
        resolve(value);
      }
    };

    socket.setTimeout(timeoutMs);
    socket.once("connect", () => finish(true));
    socket.once("timeout", () => finish(false));
    socket.once("error", () => finish(false));
    socket.connect(port, host);
  });
}

function waitForPortClosed(port, timeoutMs = 10000) {
  const startedAt = Date.now();
  return new Promise((resolve, reject) => {
    const poll = async () => {
      const listening = await portIsListening(port);
      if (!listening) {
        resolve();
        return;
      }
      if (Date.now() - startedAt > timeoutMs) {
        reject(new Error(`Timed out waiting for port ${port} to close`));
        return;
      }
      setTimeout(poll, 250);
    };
    void poll();
  });
}

async function terminateDesktopRuntime(pattern, label, port) {
  await new Promise((resolve) => {
    const killer = spawn("bash", ["-lc", `pkill -f "${pattern}" 2>/dev/null || true`], {
      cwd: repoRoot,
      env: process.env,
      stdio: ["ignore", "pipe", "pipe"]
    });

    killer.stdout?.on("data", (chunk) => process.stdout.write(`[${label}-cleanup] ${chunk}`));
    killer.stderr?.on("data", (chunk) => process.stderr.write(`[${label}-cleanup] ${chunk}`));
    killer.on("exit", () => resolve());
  });

  if (await portIsListening(port)) {
    await waitForPortClosed(port);
  }
}

async function bootstrapBackend() {
  const python = resolvePythonCommand();
  const env = commonEnvironment();

  await new Promise((resolve, reject) => {
    const bootstrap = spawn(python, ["-m", "app.db.bootstrap"], {
      cwd: backendDir,
      env,
      stdio: ["ignore", "pipe", "pipe"]
    });

    bootstrap.stdout?.on("data", (chunk) => process.stdout.write(`[bootstrap] ${chunk}`));
    bootstrap.stderr?.on("data", (chunk) => process.stderr.write(`[bootstrap] ${chunk}`));
    bootstrap.on("error", (error) => {
      reject(new Error(`Database bootstrap could not be started: ${error.message}`));
    });
    bootstrap.on("exit", (code) => {
      if (code === 0) {
        resolve();
        return;
      }
      reject(new Error(`Database bootstrap failed with exit code ${code}`));
    });
  });

  if (!fs.existsSync(desktopDatabasePath) || fs.statSync(desktopDatabasePath).size === 0) {
    return;
  }

  const shouldSeed = !fs.existsSync(path.join(desktopDataDir, ".seeded"));
  if (!shouldSeed) {
    return;
  }

  await new Promise((resolve, reject) => {
    const seed = spawn(python, ["scripts/seed_demo_data.py", "--reset"], {
      cwd: backendDir,
      env,
      stdio: ["ignore", "pipe", "pipe"]
    });

    seed.stdout?.on("data", (chunk) => process.stdout.write(`[seed] ${chunk}`));
    seed.stderr?.on("data", (chunk) => process.stderr.write(`[seed] ${chunk}`));
    seed.on("exit", (code) => {
      if (code === 0) {
        fs.writeFileSync(path.join(desktopDataDir, ".seeded"), "ok\n", "utf8");
        resolve();
        return;
      }
      reject(new Error(`Demo seed failed with exit code ${code}`));
    });
  });
}

async function ensureFrontendBuild() {
  if (fs.existsSync(path.join(desktopFrontendBuildDir, "BUILD_ID"))) {
    return;
  }

  process.stdout.write("[frontend-build] Creating desktop production build...\n");
  const npmCommand = resolveNpmCommand();
  const env = {
    ...commonEnvironment(),
    NODE_ENV: "production"
  };

  await new Promise((resolve, reject) => {
    const build = spawn(npmCommand, ["run", "build"], {
      cwd: frontendDir,
      env,
      stdio: ["ignore", "pipe", "pipe"]
    });

    build.stdout?.on("data", (chunk) => process.stdout.write(`[frontend-build] ${chunk}`));
    build.stderr?.on("data", (chunk) => process.stderr.write(`[frontend-build] ${chunk}`));
    build.on("error", (error) => {
      reject(new Error(`Frontend build could not be started: ${error.message}`));
    });
    build.on("exit", (code) => {
      if (code === 0) {
        process.stdout.write("[frontend-build] Desktop production build complete.\n");
        resolve();
        return;
      }
      reject(new Error(`Frontend build failed with exit code ${code}`));
    });
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1600,
    height: 980,
    minWidth: 1280,
    minHeight: 820,
    backgroundColor: "#04111d",
    title: "Helix FraudOps",
    autoHideMenuBar: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true
    }
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  mainWindow.loadURL(FRONTEND_URL);
}

async function startServices() {
  const env = commonEnvironment();
  const python = resolvePythonCommand();
  const npmCommand = resolveNpmCommand();

  await bootstrapBackend();

  const backendHealthUrl = `${BACKEND_URL}/health`;
  const backendAlreadyRunning = await urlIsHealthy(backendHealthUrl);
  if (!backendAlreadyRunning) {
    await terminateDesktopRuntime(
      `uvicorn app.main:app --host 127.0.0.1 --port ${BACKEND_PORT}`,
      "backend",
      BACKEND_PORT
    );
    spawnManagedProcess(
      "backend",
      python,
      ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(BACKEND_PORT)],
      { cwd: backendDir, env }
    );
    await waitForUrl(backendHealthUrl);
  }

  const frontendAlreadyRunning = await urlIsHealthy(FRONTEND_URL);
  if (!frontendAlreadyRunning) {
    await terminateDesktopRuntime(
      `frontend/node_modules/.bin/next .*--port ${FRONTEND_PORT}`,
      "frontend",
      FRONTEND_PORT
    );
    await ensureFrontendBuild();
    spawnManagedProcess(
      "frontend",
      npmCommand,
      ["run", "start", "--", "--hostname", "127.0.0.1", "--port", String(FRONTEND_PORT)],
      {
        cwd: frontendDir,
        env: {
          ...env,
          NODE_ENV: "production"
        }
      }
    );
    await waitForUrl(FRONTEND_URL);
  }
}

function stopServices() {
  shuttingDown = true;
  for (const child of managedProcesses) {
    if (!child.killed) {
      child.kill("SIGTERM");
    }
  }
}

app.on("before-quit", () => {
  stopServices();
});

app.on("second-instance", () => {
  if (mainWindow) {
    if (mainWindow.isMinimized()) {
      mainWindow.restore();
    }
    mainWindow.focus();
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("activate", () => {
  if (!mainWindow) {
    createWindow();
  } else {
    mainWindow.focus();
  }
});

if (hasSingleInstanceLock) {
  app.whenReady().then(async () => {
    try {
      await startServices();
      createWindow();
    } catch (error) {
      dialog.showErrorBox(
        "Helix Desktop Startup Failed",
        error instanceof Error ? error.message : "Unknown startup error"
      );
      app.quit();
    }
  });
}
