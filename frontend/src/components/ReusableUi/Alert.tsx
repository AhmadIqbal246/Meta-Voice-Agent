type AlertProps = {
  tone?: "danger" | "success";
  children: React.ReactNode;
};

export function Alert({ tone = "danger", children }: AlertProps) {
  return <div className={`alert alert-${tone}`}>{children}</div>;
}
