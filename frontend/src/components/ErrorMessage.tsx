export function ErrorMessage({ text }: { text: string }) {
  if (!text) return null;
  return (
    <p className="status failed" role="alert">
      {text}
    </p>
  );
}
