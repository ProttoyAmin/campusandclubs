import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  authentication,
  type SocialProvider,
} from "../services/authentication";
import { clearUserCache } from "@/config/query-client";
import type {
  AccountsAuthJwtRefreshCreateResponse,
  RegisterRequestWritable,
} from "@campus/api";
import type { AxiosError, AxiosResponse } from "axios";
import type { AllauthError, LoginRequest, ResetPasswordRequestResponse, SignUpError, SignUpResponse } from "../api/auth.client";
import type { AppError } from "@/settings/app/error";
import type { SignInSchemaType } from "validation/auth";
import { useGoogleLogin } from "@react-oauth/google"

export const authKeys = {
  session: ["auth", "session"] as const,
};


// export const sessionQueryOptions = queryOptions({
//   queryKey: ["session"],
//   queryFn: () => authentication.check_session(),
//   staleTime:
// })


export const useSocials = () => {
  const socialLogin = useMutation({
    mutationFn: async (provider: SocialProvider) =>
      authentication.submitSocialLogin(provider),
    // onSuccess: () => {
    //   queryClient.invalidateQueries({ queryKey: authKeys.session });
    // },
  });

  return { socialLogin };
};

export const useProviderLogin = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (code: string) =>
      authentication.provider_login_by_code(code),
    onSuccess: () => {
      // A different account may be signing in: drop the previous user's data.
      clearUserCache(queryClient);
      queryClient.invalidateQueries({ queryKey: authKeys.session });
    },
  });
};

export const useReactGoogleLogin = () => useGoogleLogin({
  flow: "auth-code",
  onSuccess: (response) => {
    const code = response.code;
    if (code) {
      try {
        authentication.provider_login_by_code(code);
      } catch (error) {
        console.error("Google login failed:", error);
      }
    } else {
      console.error("Google login failed: No code received");
    }
  },
  onError: (error) => {
    console.error("Google login failed:", error);
  },
  redirect_uri: "http://localhost:3000/auth/callback",
})

export const useSession = () => {
  return useQuery({
    queryKey: authKeys.session,
    queryFn: () => authentication.check_session(),
    staleTime: 1000 * 60 * 5,
    retry: false,
  });
};

export const useAuth = () => {
  const queryClient = useQueryClient();
  const logout = useMutation({
    mutationFn: async () => {
      await authentication.logout();
      // Forget everything the signed-out user loaded before marking them anonymous.
      clearUserCache(queryClient);

      queryClient.setQueryData(authKeys.session, false);

      await queryClient.invalidateQueries({
        queryKey: authKeys.session,
      });
    },
  });

  const verifyEmail = useMutation<
    AxiosResponse<void>,
    AppError<AllauthError>,
    string
  >({
    mutationFn: (key: string) => authentication.verify_email(key),
  });

  const signUp = useMutation<
    AxiosResponse<SignUpResponse>,
    AppError<SignUpError>,
    RegisterRequestWritable
  >({
    mutationFn: (data) => authentication.sign_up(data),
  });

  const login = useMutation<
    AxiosResponse<AccountsAuthJwtRefreshCreateResponse>,
    AppError<AllauthError>,
    LoginRequest
  >({
    mutationFn: (data) => authentication.login(data),
    onSuccess: () => {
      // A different account may be signing in: drop the previous user's data.
      clearUserCache(queryClient);
      queryClient.invalidateQueries({ queryKey: authKeys.session });
    },
  });

  const forgotPassword = useMutation<ResetPasswordRequestResponse, AppError<AllauthError>, string>({
    mutationFn: (email: string) => {
      return authentication.request_password_reset(email);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: authKeys.session });
    },
  });

  const resetPassword = useMutation<
    AxiosResponse,
    AppError<AllauthError>,
    { key: string; new_password: string }
  >({
    mutationFn: ({ key, new_password }) => {
      return authentication.reset_password(key, new_password);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: authKeys.session });
    },
  });

  const resetPasswordVerify = useMutation<
    AxiosResponse,
    AppError<AllauthError>,
    { code: string; }
  >({
    mutationFn: ({ code }) => {
      return authentication.reset_password_verify(code);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: authKeys.session });
    },
  });

  return {
    logout,
    login,
    signUp,
    forgotPassword,
    resetPassword,
    verifyEmail,
    resetPasswordVerify,
  };
};
