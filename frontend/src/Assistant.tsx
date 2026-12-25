import { useMutation } from "@tanstack/react-query";
import { api } from "./api";
import { Button } from "./ui/button";
export function Assistant() {
  const send = useMutation({
    mutationFn: (question: string) =>
      api<{ answer: string; citation?: string; title?: string }>("assistant/", {
        question,
      }),
  });
  return (
    <div className="stack">
      <h1>Information assistant</h1>
      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          send.mutate(String(new FormData(e.currentTarget).get("question")));
        }}
      >
        <h2>Explore approved references</h2>
        <p>
          Gemini selects a relevant passage from the local library. The question
          and retrieved excerpts may be sent to Google. Never include personal
          or medical identifiers.
        </p>
        <label>
          Educational question
          <textarea name="question" required minLength={3} maxLength={500} />
        </label>
        <Button disabled={send.isPending}>Find a passage</Button>
        {send.error && <p role="alert">{send.error.message}</p>}
        {send.data && (
          <article className="stack">
            <p>{send.data.answer}</p>
            {send.data.citation && (
              <a rel="noreferrer" target="_blank" href={send.data.citation}>
                {send.data.title} ↗
              </a>
            )}
          </article>
        )}
      </form>
    </div>
  );
}
