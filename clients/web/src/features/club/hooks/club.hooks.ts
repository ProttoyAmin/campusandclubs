import { useMutation, useQuery } from "@tanstack/react-query";
import { club } from "../services/clubs";
import { getClientQueryClient } from "@/config/query-client";
import type { ClubJoinErrorResponse } from "@/features/club/types/club-join";
import type {
  ClubCreateRequestWritable,
  DepartmentTemplate,
  PaginatedClubList,
  PatchedClubDetailRequest,
} from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { type ApplicationCreateRequest, type ClubDetailExtended, type ClubRoleUpdatePayload, type PaginaatedClubPostsResponse, type InvitationResponse } from "../http/club.http";
import type { JoinMode, Privacy, Scope } from "validation/club";
import type { ClubRoleCreateSchemaType } from "validation/club";

export const useInvite = (code: string) => {
  const getInvite = useQuery<InvitationResponse, AppError<{}>>({
    queryKey: ["invite", code],
    queryFn: () => club.getInvite(code),
  });

  const acceptInvite = (clubId: string) => useMutation({
    mutationFn: (invite_code: string) => club.acceptInvite(clubId, invite_code),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", clubId, "invites"] });

    },
    onError: (error: AppError<APIError>) => {
      console.log("Error accepting invite:", error.response.data.detail);
    },
  });

  return {
    acceptInvite,
    getInvite
  }
}

export const useClubInvites = (id: string, enabled = true) => {
  const invites = useQuery({
    queryKey: ["club", id, "invites"],
    queryFn: () => club.getInvites(id),
    enabled: enabled && Boolean(id)
  });

  const createInvite = useMutation({
    mutationFn: () => club.createInvite(id),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error creating invite:", error.response.data.detail);
    },
  });

  const acceptInvite = useMutation({
    mutationFn: (invite_code: string) => club.acceptInvite(id, invite_code),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error accepting invite:", error.response.data.detail);
    },
  });

  const removeInvite = useMutation({
    mutationFn: (invite_code: string) => club.removeInvite(id, invite_code),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", id, "invites"] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error removing invite:", error.response.data.detail);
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

export const useClub = (slug: string) => {
  return useQuery<ClubDetailExtended, AppError>({
    queryKey: ["club", slug],
    queryFn: () => {
      return club.club(slug);
    },
  });
};

export const useClubInfo = (slug: string) => {
  const posts = useQuery<PaginaatedClubPostsResponse, AppError>({
    queryKey: ["club", slug, "posts"],
    queryFn: () => {
      return club.posts(slug);
    },
  });

  const postsWithMedia = useQuery<PaginaatedClubPostsResponse, AppError>({
    queryKey: ["club", slug, "posts", "media"],
    queryFn: () => {
      return club.posts(slug, "True");
    },
  });

  const postsWithoutMedia = useQuery<PaginaatedClubPostsResponse, AppError>({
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

  const createRole = (clubId: string, enabled?: boolean) => useMutation({
    mutationFn: async (data: ClubRoleCreateSchemaType) => await club.create_role(clubId, data),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug, "roles"] });
    },
  })

  return { posts, postsWithMedia, postsWithoutMedia, getRoles, createRole };
};

export const useRole = (clubId: string, roleId: string) => useQuery({
  queryKey: [clubId, roleId],
  queryFn: () => club.role(clubId, roleId)
})

export const useUpdateRole = (clubId: string, roleId: string, slug: string) =>
  useMutation({
    mutationFn: (data: ClubRoleUpdatePayload) =>
      club.update_role(clubId, roleId, data),
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: [clubId, roleId] });
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug, "roles"] });
    },
  });

export const useClubPermissions = () => useQuery({
  queryKey: ["club", "permissions"],
  queryFn: () => {
    return club.permissions();
  },
});

export const useUpdateClub = (slug: string) => {
  const update = (id: string) => useMutation({
    mutationFn: (data: PatchedClubDetailRequest) => {
      const response = club.update(id, data);
      return response;
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error updating club:", error.response.data);
    },
  });

  const updatePrivacyJoinMode = (id: string) => useMutation({
    mutationFn: (data: { privacy: Privacy, join_mode: JoinMode }) => {
      return club.updatePrivacy(id, data);
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error updating club privacy:", error.response.data);
    },
  })

  const updateScope = (id: string) => useMutation({
    mutationFn: (data: { scope: Scope }) => {
      return club.updateScope(id, data);
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error updating club scope:", error.response.data);
    },
  })

  const leave = (id: string) => useMutation({
    mutationFn: () => {
      return club.leave(id);
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error leaving club:", error.response.data.detail);
    },
  });

  return { update, updatePrivacyJoinMode, updateScope, leave };
};

export const useJoin = (id: string, slug: string) => {
  return useMutation<any, AppError<ClubJoinErrorResponse>, any>({
    mutationFn: () => {
      const response = club.join(id);
      return response;
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error) => {
      console.log("Error joining club:", error.response.data.detail);
    },
  });
};

export const useApplyToClub = (id: string, slug: string) => {
  return useMutation({
    mutationFn: (data: ApplicationCreateRequest) => {
      const response = club.apply(id, data);
      return response;
    },      
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: ClubJoinErrorResponse) => {
      console.log("Error applying to club:", error.detail);
    },
  });
};

export const useWithdraw = (
  id: string,
  applicationId: string,
  slug: string,
) => {
  return useMutation({
    mutationFn: () => {
      const response = club.withdrawApplication(id, applicationId);
      return response;
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["club", slug] });
    },
    onError: (error: ClubJoinErrorResponse) => {
      console.log("Error withdrawing application:", error.detail);
    },
  });
};

export const useClubs = () => {
  const clubs = useGetClubs();

  const create = useMutation({
    mutationFn: (data: ClubCreateRequestWritable) => {
      return club.create(data);
    },
    onSuccess: () => {
      getClientQueryClient().invalidateQueries({ queryKey: ["clubs"] });
      getClientQueryClient().invalidateQueries({ queryKey: ["me"] });
    },
    onError: (error: AppError<APIError>) => {
      console.log("Error creating club:", error.response.data.detail);
    },
  });

  return { clubs: clubs.data, create };
};
