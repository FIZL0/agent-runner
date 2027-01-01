import { execFile } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";

// F922: the bridge is agent-runner's own code (`python3 -m agent_runner.paseo_bridge`), so the Needs you rules
// have one copy. It runs with the Python beside the `agent-runner` command on PATH (an installed agent-runner),
// or in the checkout named by AGENT_RUNNER_REPO (a clone, as while trying a branch).
function command(): { python: string; cwd: string | undefined } {
  const repo = process.env.AGENT_RUNNER_REPO;
  if (repo) return { python: "python3", cwd: repo };
  for (const dir of (process.env.PATH ?? "").split(delimiter)) {
    const cmd = join(dir, "agent-runner");
    if (!existsSync(cmd)) continue;
    const real = realpathSync(cmd);
    const python = join(dirname(real), "python");
    return existsSync(python) ? { python, cwd: undefined } : { python: "python3", cwd: dirname(real) };
  }
  return { python: "python3", cwd: undefined };
}

export function bridge(args: string[]): Promise<unknown> {
  const { python, cwd } = command();
  return new Promise((done, fail) => {
    execFile(python, ["-m", "agent_runner.paseo_bridge", ...args], { cwd, timeout: 60_000 },
      (err, stdout, stderr) => {
        try {
          done(JSON.parse(stdout));
        } catch {
          // F933: an installed agent-runner older than this plugin has no bridge; say what to do.
          if (String(stderr).includes("No module named agent_runner.paseo_bridge"))
            return fail(new Error("The installed agent-runner is older than this plugin. Update agent-runner, "
              + "or start the Paseo daemon with AGENT_RUNNER_REPO set to an agent-runner checkout."));
          fail(new Error(String(stderr || err?.message || "agent-runner gave no answer").slice(0, 400)));
        }
      });
  });
}
