/**
 * The message to show for a failed API request. The backend answers errors
 * as `{errors: [{message, code, param?}]}`; older endpoints use
 * `message` or `detail`.
 */
export function errorMessage(error: unknown, fallback = "Something went wrong. Please try again."): string {
  const data = (error as {
    response?: { data?: { message?: string; detail?: string; errors?: { message?: string }[] } };
  })?.response?.data;
  return data?.errors?.[0]?.message ?? data?.message ?? data?.detail ?? fallback;
}
