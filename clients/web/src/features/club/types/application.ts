import type { AnswerPayloadRequest, MembershipApplicationCreateRequest } from "@campus/api";

export interface ApplicationType {
    id: string;
    applicant: {
        id: string;
        name: string;
        username: string;
        avatar: string;
    };
    club: string;
    status: "pending" | "approved" | "rejected" | "withdrawn";
    reviewed_by: string | any;
    reviewed_at: string | any;
    message: string | null;
}

/** One answer in POST /clubs/:id/apply/ (question ids are numbers). */
export type AnswerCreateRequest = AnswerPayloadRequest;

/** POST /clubs/:id/apply/: a message, or answers when the club has a form. */
export type ApplicationCreateRequest = MembershipApplicationCreateRequest;
