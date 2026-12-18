export function handoffAvailable(
  approved: number | null,
  current: number,
  saveStatus: string,
) {
  return approved === current && saveStatus === "Saved";
}
export function failureState(error: unknown) {
  return String(error).includes("newer version")
    ? "Version conflict"
    : "Save failed";
}
