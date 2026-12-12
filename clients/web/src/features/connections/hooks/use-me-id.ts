import { useSession } from "@/features/auth/hooks";

/** The signed-in user's id, or undefined for visitors. */
export function useMeId(): string | undefined {
  const { data: session } = useSession();
  return (session?.data?.user as { id?: string } | undefined)?.id;
}
