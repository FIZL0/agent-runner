import type { PluginServerContext } from "@getpaseo/plugin/server";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { bridge } from "./server/bridge";
import { answerRpc, needsRpc, type Card } from "./shared/rpc";

type Needs = { cards: Card[]; down: { project: string; root: string; why: string }[] };

async function needs(): Promise<Needs & { error: string }> {
  try {
    const got = (await bridge(["needs"])) as Needs;
    return { cards: got.cards ?? [], down: got.down ?? [], error: "" };
  } catch (e) {
    return { cards: [], down: [], error: String((e as Error).message) };
  }
}

export default function contribute(server: PluginServerContext) {
  server.handle(needsRpc, () => needs());
  server.handle(answerRpc, async ({ root, id, value, typed }) => {
    try {
      const r = (await bridge(["answer", root, id, value, ...(typed ? ["--typed"] : [])])) as { ok: boolean; out: string };
      return { ok: Boolean(r.ok), out: String(r.out ?? "") };
    } catch (e) {
      return { ok: false, out: String((e as Error).message) };
    }
  });

  // A notification for each card that is new since the last look, so the phone hears of it like a Paseo agent's.
  const seenFile = join(server.dataDir, "seen.json");
  let seen = new Set<string>();
  let first = true;
  try {
    seen = new Set(JSON.parse(readFileSync(seenFile, "utf8")) as string[]);
    first = false;
  } catch {
    // first start: every card already waiting counts as seen below, so nothing floods in
  }
  const look = async () => {
    const { cards, down, error } = await needs();
    if (error) return;
    for (const c of cards) {
      const key = `${c.project}/${c.id}`;
      if (seen.has(key)) continue;
      seen.add(key);
      if (first) continue;
      await server.notifications.send({
        title: `${c.project}: needs you`,
        body: c.question || c.topic,
        key,
        open: { type: "screen", screenId: "needs", params: { card: key } },
      }).catch(() => undefined);
    }
    first = false;
    // keep what was seen of a project whose run page is down this time, so it does not notify again on return
    const gone = new Set(down.map((d) => d.project));
    seen = new Set([...cards.map((c) => `${c.project}/${c.id}`),
      ...[...seen].filter((k) => gone.has(k.split("/")[0]))]);
    try {
      writeFileSync(seenFile, JSON.stringify([...seen]));
    } catch {
      // a seen list not kept only means one repeat notification
    }
  };
  void look();
  const timer = setInterval(() => void look(), 120_000);
  return () => clearInterval(timer);
}
