import type { AxiosInstance } from "axios";
import type {
  MembershipApplication,
  ClubsApplicationsListResponse,
  MembershipApplicationCreate,
  UserMinimal,
} from "@campus/api";
import { BaseClient, endpoints } from "@/settings/api";
import type { QuestionType } from "../components/club/application-forms";


export type ApplicationStatus = "pending" | "interview_scheduled" | "approved" | "rejected" | "withdrawn";

/** Still waiting for a decision: the only ones a reviewer can act on. */
export const OPEN_APPLICATION_STATUSES: readonly ApplicationStatus[] = ["pending", "interview_scheduled"];

export type Applications = MembershipApplicationCreate & {
  readonly id: string
  readonly applicant: UserMinimal
  readonly status: ApplicationStatus
  readonly reviewed_by: UserMinimal | null
  readonly reviewed_at: string | null
  readonly submission: Submission | null
  readonly created_at: string
}

export type ApplicationReviewAction = "approve" | "interview" | "reject";

/** POST /clubs/:id/applications/review/ */
export type ApplicationReviewPayload = {
  action: ApplicationReviewAction
  application_ids: number[]
  /** Approve only, optional: place the new members in these units. */
  unit_ids?: number[]
}

/** Each application is checked on its own; the ones that can't take the action are skipped. */
export type ApplicationReviewResult = {
  done: number[]
  skipped: { id: number; reason: string }[]
}

export type Submission = {
  id: string;
  form_id: string;
  submitted_at: string;
  answers: FormAnswer[]
}

export type FormAnswer = {
  question_id: string
  question: string
  answer: string
  type: QuestionType
}

export class ClubsApplicationsClient extends BaseClient<
  ClubsApplicationsListResponse,
  MembershipApplication,
  unknown
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.clubs.base, client);
  }

  /** Paginated since the admin-flow backend change; `status` filters on the server. */
  public async list(clubId: string, status?: string) {
    return this.client.get<{ count: number; next: string | null; previous: string | null; results: Applications[] }>(
      `${this.endpoint}${clubId}/applications/`,
      { params: { page_size: 100, ...(status ? { status } : {}) } },
    );
  }

  public async getApplicationForms(clubId: string) {
    return this.client.get(
      `${this.endpoint}${clubId}/application-forms/`,
    );
  }

  public async createApplicationForm(clubId: string, data: any) {
    return this.client.post(
      `${this.endpoint}${clubId}/application-forms/`,
      data,
    );
  }

  public async fetchApplication(clubId: string, applicationId: string) {
    return this.client.get<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/${applicationId}/`,
    );
  }
  public async approveApplication(clubId: string, applicationId: string) {
    return this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/${applicationId}/approve/`,
      {},
    );
  }

  public async review(clubId: string, data: ApplicationReviewPayload) {
    return this.client.post<ApplicationReviewResult>(
      `${this.endpoint}${clubId}/applications/review/`,
      data,
    );
  }

  public async bulkApplicationsApprove(clubId: string, application_ids: string[]) {
    return this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/bulk-approve/`,
      { application_ids },
    );
  }

  public async bulkApplicationsReject(clubId: string, application_ids: string[]) {
    return this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/bulk-reject/`,
      { application_ids },
    );
  }

  public async rejectApplication(clubId: string, applicationId: string) {
    return this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/${applicationId}/reject/`,
      {},
    );
  }
}

export const applicationClient = new ClubsApplicationsClient();
