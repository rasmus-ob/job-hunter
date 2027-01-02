import { useCallback, useState } from "react";

/**
 * For everything that talks to the backend. Runs the action and keeps the error text if it fails.
 * The answer is true if it worked.
 */
export function useAttempt() {
  const [error, setError] = useState("");

  const attempt = useCallback(async (action: () => Promise<void>) => {
    try {
      await action();
      setError("");
      return true;
    } catch (error) {
      setError(error instanceof Error ? error.message : "Något gick fel. Försök igen.");
      return false;
    }
  }, []);

  return [error, attempt] as const;
}
