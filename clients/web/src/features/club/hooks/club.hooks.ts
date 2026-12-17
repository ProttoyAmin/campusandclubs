import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { club } from "../services/clubs";
import type { ClubJoinErrorResponse } from "@/features/club/types/club-join";
import type {
  DepartmentTemplate,
  PaginatedClubList,
} from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { type ApplicationCreateRequest, type ClubCreatePayload, type ClubDetailExtended, type ClubSettingsUpdate, type PaginatedClubPostsResponse, type InvitationResponse } from "@/features/club/types";
import type { ServerError } from "@/settings/api";

export const useInvite = (code: string) => {
  const queryClient = useQueryClient();
  const getInvite = useQuery<InvitationResponse, AppError<{}>>({
    queryKey: ["invite", code],
    queryFn: () => club.getInvite(code),
  });

  const acceptInvite = (clubId: string) => useMutation({
    mutationFn: (invite_code: string) => club.acceptInvite(clubId, invite_code),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", clubId, "invites"] });

    },
  });

  return {
    acceptInvite,
    getInvite
  }
}

export const useClubInvites = (id: string, enabled = true) => {
  const queryClient = useQueryClient();
  const invites = useQuery({
    queryKey: ["club", id, "invites"],
    queryFn: () => club.getInvites(id),
    enabled: enabled && Boolean(id)
  });

  const createInvite = useMutation({
    mutationFn: () => club.createInvite(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
  });

  const acceptInvite = useMutation({
    mutationFn: (invite_code: string) => club.acceptInvite(id, invite_code),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
  });

  const removeInvite = useMutation({
    mutationFn: (invite_code: string) => club.removeInvite(id, invite_code),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
  });

  return { invites, createInvite, acceptInvite, removeInvite };
};

export const useGetClubs = () => {
  return useQuery<PaginatedClubList, AppError<{}>>({
    queryKey: ["clubs"],
    queryFn: () => {
      const response = club.clubs();
      return response;
    },
  });
};

export const useDepartmentTemplates = () => {
  return useQuery<DepartmentTemplate[], AppError<{}>>({
    queryKey: ["department-templates"],
    queryFn: () => club.department_templates(),
  });
};

export const useClub = (slug: string | undefined) => {
  return useQuery<ClubDetailExtended, AppError>({
    queryKey: ["club", slug],
    queryFn: () => club.club(slug!),
    enabled: Boolean(slug),
    // A missing or hidden club won't appear on a retry.
    retry: (count, error) => ![403, 404].includes(error.status ?? 0) && count < 2,
  });
};

export const useClubInfo = (slug: string) => {
  const posts = useQuery<PaginatedClubPostsResponse, AppError>({
    queryKey: ["club", slug, "posts"],
    queryFn: () => {
      return club.posts(slug);
    },
  });

  const postsWithMedia = useQuery<PaginatedClubPostsResponse, AppError>({
    queryKey: ["club", slug, "posts", "media"],
    queryFn: () => {
      return club.posts(slug, "True");
    },
  });

  const postsWithoutMedia = useQuery<PaginatedClubPostsResponse, AppError>({
    queryKey: ["club", slug, "posts", "no-media"],
    queryFn: () => {
      return club.posts(slug, "False");
    },
  });

  const getRoles = (clubId: string, enabled?: boolean) => useQuery({
    queryKey: ["club", slug, "roles"],
    queryFn: () => {
      return club.roles(clubId);
    },
    enabled: enabled
  });

  return { posts, postsWithMedia, postsWithoutMedia, getRoles };
};

export const useRole = (clubId: string, roleId: string, enabled = true) => useQuery({
  queryKey: [clubId, roleId],
  queryFn: () => club.role(clubId, roleId),
  enabled: enabled && Boolean(clubId) && Boolean(roleId),
})


/**
 * GET /clubs/:id/permissions/ — the permissions this club can grant, grouped
 * by tier, for the role editor. Only the modules that are on are listed, and
 * they follow the club's settings (Units, and Joining for applications,
 * interviews and leave requests), so the list is refetched whenever the
 * editor opens instead of being cached for good.
 */
export const useClubPermissions = (clubId: string) => useQuery({
  queryKey: ["club", clubId, "permissions"],
  queryFn: () => club.permissions(clubId),
  enabled: Boolean(clubId),
  staleTime: 0,
  refetchOnMount: "always",
});

export const useUpdateClub = (slug: string) => {
  const queryClient = useQueryClient();
  const update = (id: string) => useMutation({
    mutationFn: (data: ClubSettingsUpdate) => {
      const response = club.update(id, data);
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error updating club:", error.response?.data);
    },
  });

  const leave = (id: string) => useMutation({
    mutationFn: () => {
      return club.leave(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error leaving club:", error.response?.data?.errors?.[0]?.message);
    },
  });

  return { update, leave };
};

export const useJoin = (id: string, slug: string) => {
  const queryClient = useQueryClient();
  return useMutation<any, AppError<ServerError>, any>({
    mutationFn: () => {
      const response = club.join(id);
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", slug] });
    }
  });
};

export const useApplyToClub = (id: string, slug: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ApplicationCreateRequest) => {
      const response = club.apply(id, data);
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<ServerError>) => {
      console.log("Error applying to club:", error.response?.data?.errors?.[0]?.message);
    },
  });
};

export const useWithdraw = (
  id: string,
  applicationId: string,
  slug: string,
) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => {
      const response = club.withdrawApplication(id, applicationId);
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: ClubJoinErrorResponse) => {
      console.log("Error withdrawing application:", error.detail);
    },
  });
};

export const useClubs = () => {
  const queryClient = useQueryClient();
  const clubs = useGetClubs();

  const create = useMutation({
    mutationFn: (data: ClubCreatePayload) => {
      return club.create(data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["clubs"] });
      queryClient.invalidateQueries({ queryKey: ["me"] });
    },
  });

  return { clubs: clubs.data, create };
};
