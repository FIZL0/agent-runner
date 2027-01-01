import { defineRpc } from "@getpaseo/plugin";
import { z } from "zod";

// F922: one decision card: a Needs you item or a waiting concept, from agent_runner/paseo_bridge.py.
export const answerShape = z.object({
  label: z.string(),
  value: z.string(),
  rec: z.boolean(),
  plus: z.string(),
  minus: z.string(),
});

export const cardShape = z.object({
  project: z.string(),
  root: z.string(),
  id: z.string(),
  kind: z.string(),
  topic: z.string(),
  question: z.string(),
  age: z.string(),
  steps: z.array(z.string()),
  notes: z.array(z.string()),
  answers: z.array(answerShape),
  options: z.array(z.object({ name: z.string(), rec: z.boolean(), body: z.array(z.string()) })),
  link: z.string(),
});

export type Card = z.infer<typeof cardShape>;

export const needsRpc = defineRpc({
  name: "needs.list",
  input: z.object({}),
  output: z.object({
    cards: z.array(cardShape),
    down: z.array(z.object({ project: z.string(), root: z.string(), why: z.string() })),
    error: z.string(),
  }),
});

export const answerRpc = defineRpc({
  name: "needs.answer",
  input: z.object({ root: z.string(), id: z.string(), value: z.string(), typed: z.boolean() }),
  output: z.object({ ok: z.boolean(), out: z.string() }),
});
