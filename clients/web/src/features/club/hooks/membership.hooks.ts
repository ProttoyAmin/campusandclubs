import { useQuery } from "@tanstack/react-query";
import { club } from "../services/clubs";
import type { AppError } from "@/settings/app/error";
import type { MemberDetail } from "../types/member-detail";


export const useMembers = (clubId: string) => {
    return useQuery({
        queryKey: ["members", clubId],
        queryFn: () => club.members.list(clubId),
    });
};


export const useMemberDetail = (clubId?: string, username?: string) => {
    return useQuery<MemberDetail, AppError>({
        queryKey: ["club", clubId, "members", username],
        queryFn: () => club.members.detail(clubId!, username!),
        enabled: Boolean(clubId && username),
        retry: (count, error) => error.status !== 404 && error.status !== 403 && count < 2,
    });
};


export const useMembership = () => {
    const memberDetails = (clubId: string, memberId: string) => {
        return useQuery({
            queryKey: ["member", clubId, memberId],
            queryFn: () => club.members.member(clubId, memberId),
        });
    };

    const searchMembers = (clubId: string, query: string) => {
        return useQuery({
            queryKey: ["search", clubId, query],
            queryFn: () => club.members.search(clubId, query),
        });
    };

    return { memberDetails, searchMembers };
}