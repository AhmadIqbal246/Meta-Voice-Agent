import type { InputHTMLAttributes } from "react";

type FormFieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  error?: string;
};

export function FormField({ label, error, id, className = "", ...props }: FormFieldProps) {
  const fieldId = id || props.name;
  return (
    <label className="flex flex-col gap-2" htmlFor={fieldId}>
      <span className="text-sm font-medium text-fg">{label}</span>
      <input id={fieldId} className={`field ${className}`.trim()} {...props} />
      {error ? <span className="text-sm text-danger">{error}</span> : null}
    </label>
  );
}
