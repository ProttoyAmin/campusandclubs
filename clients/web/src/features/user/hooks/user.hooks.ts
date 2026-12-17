import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { accounts } from "../services/account.service";
import type {
  PatchedUserUpdateRequest,
  UserDetail,
  UserEmail,
} from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { ApiErrorBody as AllauthError } from "@/features/auth/types";
import type { PaginatedClubPostsResponse } from "@/features/club/types";
import type { ChangePasswordSchemaType } from "validation/auth";
import type { UserEmailList } from "../api/user.client";
import type { AppSession } from "@/features/auth/types";
import type { ServerError } from "@/settings/api";

export const useUsers = () => {
  return useQuery({
    queryKey: ["users"],
    queryFn: () => {
      return accounts.users();
    },
  });
};

export const useAccount = () => {
  const queryClient = useQueryClient();
  const addEmail = useMutation<UserEmailList, AppError<AllauthError>, string>({
    mutationFn: (email: string) => {
      return accounts.add_email(email);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emails"] });
    },
  });

  const verifyAccountEmail = useMutation<
    Awaited<ReturnType<typeof accounts.verify_email>>,
    AppError<AllauthError>,
    string
  >({
    mutationFn: (code: string) => accounts.verify_email(code),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emails"] });
    },
  });

  const resendVerification = useMutation<
    Awaited<ReturnType<typeof accounts.resend_email_verification>>,
    AppError<AllauthError>,
    string
  >({
    mutationFn: (email: string) => accounts.resend_email_verification(email),
  });

  const deleteEmail = useMutation<UserEmailList, AppError<AllauthError>, string>({
    mutationFn: (email: string) => {
      return accounts.delete_email(email);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emails"] });
    },
  });

  const requestEmailVerification = useMutation<
    UserEmail,
    AppError<AllauthError>,
    string
  >({
    mutationFn: (email: string) => {
      return accounts.request_email_verification(email);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emails"] });
    },
  });

  const changePrimaryEmail = useMutation<
    UserEmailList,
    AppError<AllauthError>,
    string
  >({
    mutationFn: (email: string) => {
      return accounts.change_primary_email(email);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emails"] });
    },
  });

  const passwordChange = useMutation<
    AppSession,
    AppError<AllauthError>,
    ChangePasswordSchemaType
  >({
    mutationFn: (data) => {
      return accounts.password_change(
        data,
        queryClient.getQueryData<AppSession>(["auth", "session"]),
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auth", "session"] });
    },
  });

  return {
    addEmail,
    verifyAccountEmail,
    resendVerification,
    deleteEmail,
    requestEmailVerification,
    changePrimaryEmail,
    passwordChange,
  };
};

export const useEmails = () => {
  return useQuery<UserEmailList>({
    queryKey: ["emails"],
    queryFn: () => {
      return accounts.user.emails();
    },
  });
};

export const useAffiliations = () => {
  return useQuery({
    queryKey: ["affiliations"],
    queryFn: () => {
      return accounts.user.affiliations();
    },
  });
};

export const useProfile = (username?: string) => {
  const queryClient = useQueryClient();
  const emails = useEmails();
  const affiliations = useAffiliations();
  const me = useMe();

  const clubs = useQuery({
    queryKey: ["me", "clubs"],
    queryFn: () => {
      return accounts.user.clubs();
    },
  });

  const updateProfile = useMutation({
    mutationFn: (data: PatchedUserUpdateRequest) => {
      return accounts.user.update(data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      if (username) {
        queryClient.invalidateQueries({ queryKey: ["users", username] });
      }
    },
  });

  return {
    updateProfile,
    emails,
    affiliations,
    me,
    clubs,
  };
};

export const useFeed = () => {
  return useQuery({
    queryKey: ["feed"],
    queryFn: () => {
      return accounts.user.feed();
    },
  });
};

export const useUser = (username: string, enable?: boolean) => {
  const user = useQuery<UserDetail | null, ServerError>({
    queryKey: ["users", username],
    queryFn: () => accounts.user.userByUsername(username),
    enabled: enable ?? !!username,
  });

  const posts = (userId: string) => useQuery<PaginatedClubPostsResponse, AppError>({
    queryKey: ["users", username, "posts"],
    queryFn: () => accounts.user.posts(userId),
  });

  const postsWithMedia = (userId: string) => useQuery<PaginatedClubPostsResponse, AppError>({
    queryKey: ["users", username, "posts", "media"],
    queryFn: () => {
      return accounts.user.posts(userId, "True");
    },
    enabled: !!userId,
  });

  return { user, posts, postsWithMedia };
};

export const useMe = () => {
  return useQuery({
    queryKey: ["users", "me"],
    queryFn: () => {
      return accounts.user.me();
    },
  });
};

export const useMeSessions = () => {
  return useQuery({
    queryKey: ["users", "me", "sessions"],
    queryFn: () => {
      return accounts.user.sessions();
    },
  });
};

export const useRevokeSession = () => {
  return useMutation({
    mutationFn: (sessionId: number) => {
      return accounts.user.revoke_session(sessionId);
    },
  });
};

export const useRevokeOtherSessions = () => {
  return useMutation({
    mutationFn: () => {
      return accounts.user.revoke_other_sessions();
    },
  });
};

export const useUpdateProfile = (username: string) => {
  const queryClient = useQueryClient();
  console.log(username);
  return useMutation({
    mutationFn: (data: PatchedUserUpdateRequest) => {
      return accounts.user.update(data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users", username] });
      queryClient.invalidateQueries({ queryKey: ["users", "me"] });
    },
  });
};

// export const useAccountActions = (user: Pick<UserProfile, "id" | "username" | "email">) => {

//   return {
//     forgotPassword,
//   };
// }
