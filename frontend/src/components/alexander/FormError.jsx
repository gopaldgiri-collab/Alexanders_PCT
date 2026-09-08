import { AlertCircle } from "lucide-react";

export const FormError = ({ message, testId = "form-error" }) =>
  message ? (
    <p data-testid={testId} role="alert" className="mt-4 flex items-start gap-2 rounded-md border border-rose-400/25 bg-rose-500/5 px-3 py-2 text-sm text-rose-200">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <span>{message}</span>
    </p>
  ) : null;
