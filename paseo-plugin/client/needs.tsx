import type { PluginTheme } from "@getpaseo/plugin";
import type { PluginScreenProps } from "@getpaseo/plugin/client";
import { useRpc } from "@getpaseo/plugin/client";
import { ExternalLink, ScrollView, TextInput, useToast } from "@getpaseo/plugin/client/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { Pressable, Text, View } from "react-native";
import { answerRpc, needsRpc, type Card } from "../shared/rpc";

// F922: agent-runner's Needs you inside Paseo. A card reads top-down: what it is about, the question, the
// answers with the recommended one first and marked, each answer's plus and minus, then a concept's options in
// full, so the person can decide from the card without opening the page.

const KIND_WORDS: Record<string, string> = {
  DECIDE: "Choose",
  CONFIRM: "Check",
  BLOCKED: "Do",
  CONCEPT: "Concept",
  READY: "Ready",
  STUCK: "Stuck",
};

function useStyles(theme: PluginTheme, compact: boolean) {
  const c = theme.colors;
  return useMemo(
    () => ({
      screen: { flex: 1, backgroundColor: c.surface0 },
      inner: { padding: compact ? 12 : 24, gap: 12 },
      head: { color: c.foreground, fontSize: 20, fontWeight: "600" as const },
      muted: { color: c.foregroundMuted, fontSize: 13 },
      card: { backgroundColor: c.surface1, borderColor: c.border, borderWidth: 1, borderRadius: 10, padding: 14, gap: 8 },
      chipRow: { flexDirection: "row" as const, gap: 8, alignItems: "center" as const, flexWrap: "wrap" as const },
      chip: { color: c.accent, fontSize: 12, fontWeight: "600" as const },
      topic: { color: c.foregroundMuted, fontSize: 14 },
      question: { color: c.foreground, fontSize: 17, fontWeight: "600" as const },
      text: { color: c.foreground, fontSize: 14 },
      answer: { borderColor: c.border, borderWidth: 1, borderRadius: 8, padding: 10, gap: 2 },
      answerRec: { borderColor: c.accent, backgroundColor: c.accent, borderWidth: 1, borderRadius: 8, padding: 10, gap: 2 },
      answerText: { color: c.foreground, fontSize: 15, fontWeight: "600" as const },
      answerRecText: { color: c.accentForeground, fontSize: 15, fontWeight: "600" as const },
      plus: { color: c.statusSuccess, fontSize: 13 },
      minus: { color: c.statusWarning, fontSize: 13 },
      recNote: { color: c.accentForeground, fontSize: 12 },
      option: { borderLeftColor: c.border, borderLeftWidth: 3, paddingLeft: 10, gap: 4 },
      optionRec: { borderLeftColor: c.accent, borderLeftWidth: 3, paddingLeft: 10, gap: 4 },
      input: { color: c.foreground, borderColor: c.border, borderWidth: 1, borderRadius: 8, padding: 8, flex: 1 },
      row: { flexDirection: "row" as const, gap: 8, alignItems: "center" as const },
      send: { backgroundColor: c.surface2, borderRadius: 8, paddingVertical: 8, paddingHorizontal: 12 },
      danger: { color: c.statusDanger, fontSize: 13 },
    }),
    [theme, compact],
  );
}

type Styles = ReturnType<typeof useStyles>;

function Options({ card, s }: { card: Card; s: Styles }) {
  const [open, setOpen] = useState<string>(card.options.find((o) => o.rec)?.name ?? "");
  if (!card.options.length) return null;
  return (
    <View style={{ gap: 8 }}>
      {card.options.map((o) => (
        <Pressable key={o.name} accessibilityRole="button" style={o.rec ? s.optionRec : s.option}
          onPress={() => setOpen(open === o.name ? "" : o.name)}>
          <Text style={s.answerText}>{o.name}</Text>
          {open === o.name ? o.body.map((b, i) => <Text key={i} style={s.text}>{b}</Text>) : (
            <Text style={s.muted} numberOfLines={1}>{o.body[0] ?? ""}</Text>
          )}
        </Pressable>
      ))}
    </View>
  );
}

function CardView({ card, s, onAnswer, busy }: {
  card: Card; s: Styles; busy: boolean; onAnswer: (value: string, typed: boolean) => void;
}) {
  const [words, setWords] = useState("");
  return (
    <View style={s.card}>
      <View style={s.chipRow}>
        <Text style={s.chip}>{KIND_WORDS[card.kind] ?? card.kind}</Text>
        <Text style={s.muted}>{card.project} · {card.id}{card.age ? ` · ${card.age}` : ""}</Text>
      </View>
      {card.topic && card.topic !== card.question ? <Text style={s.topic} numberOfLines={3}>{card.topic}</Text> : null}
      <Text style={s.question}>{card.question}</Text>
      {card.steps.filter((x) => x !== card.question).map((x, i) => <Text key={i} style={s.text}>• {x}</Text>)}
      <Options card={card} s={s} />
      {card.answers.map((a) => (
        <Pressable key={a.value} accessibilityRole="button" accessibilityLabel={a.label} disabled={busy}
          style={a.rec ? s.answerRec : s.answer} onPress={() => onAnswer(a.value, false)}>
          <Text style={a.rec ? s.answerRecText : s.answerText}>{a.label}</Text>
          {a.rec ? <Text style={s.recNote}>Recommended</Text> : null}
          {a.plus ? <Text style={a.rec ? s.recNote : s.plus}>+ {a.plus}</Text> : null}
          {a.minus ? <Text style={a.rec ? s.recNote : s.minus}>− {a.minus}</Text> : null}
        </Pressable>
      ))}
      <View style={s.row}>
        <TextInput style={s.input} value={words} onChangeText={setWords} placeholder="Or reply in your own words" />
        <Pressable accessibilityRole="button" style={s.send} disabled={busy || !words.trim()}
          onPress={() => { onAnswer(words.trim(), true); setWords(""); }}>
          <Text style={s.text}>Send</Text>
        </Pressable>
      </View>
      {card.link ? <ExternalLink href={card.link}><Text style={s.muted}>Open the full page ›</Text></ExternalLink> : null}
    </View>
  );
}

export function NeedsScreen({ theme, layout, params }: PluginScreenProps) {
  const s = useStyles(theme, layout.compact);
  const list = useRpc(needsRpc);
  const send = useRpc(answerRpc);
  const toast = useToast();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["agent-runner-needs"], queryFn: () => list({}), refetchInterval: 60_000 });
  const answer = useMutation({
    mutationFn: send,
    onSuccess: (r) => {
      toast.show(r.out || (r.ok ? "Answered" : "Not answered"), { variant: r.ok ? "success" : "error" });
      void qc.invalidateQueries({ queryKey: ["agent-runner-needs"] });
    },
  });
  const focus = String(params.card ?? "");
  const cards = [...(q.data?.cards ?? [])].sort(
    (a, b) => Number(`${b.project}/${b.id}` === focus) - Number(`${a.project}/${a.id}` === focus));
  return (
    <ScrollView style={s.screen} contentContainerStyle={s.inner}>
      <Text style={s.head}>Needs you</Text>
      {q.isLoading ? <Text style={s.muted}>Asking agent-runner…</Text> : null}
      {q.data?.error ? <Text style={s.danger}>{q.data.error}</Text> : null}
      {q.data && !q.data.error && !cards.length ? <Text style={s.muted}>Nothing waits on you.</Text> : null}
      {cards.map((c) => (
        <CardView key={`${c.project}/${c.id}`} card={c} s={s} busy={answer.isPending}
          onAnswer={(value, typed) => answer.mutate({ root: c.root, id: c.id, value, typed })} />
      ))}
      {(q.data?.down ?? []).map((d) => (
        <Text key={d.root} style={s.muted}>{d.project}: {d.why}</Text>
      ))}
    </ScrollView>
  );
}
