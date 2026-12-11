import type { AxiosInstance } from "axios";
import type {
  ClubsApplicationsCreateResponse,
  ClubsApplicationsList2Response,
  MembershipApplicationCreate,
  UserMinimal,
} from "@campus/api";
import { BaseClient, endpoints } from "@/settings/api";
import type { QuestionType } from "../components/club/application-forms";


export type Applications = MembershipApplicationCreate & {
  readonly reviewed_by: UserMinimal
  readonly submission: Submission
  readonly created_at: string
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
  ClubsApplicationsList2Response,
  ClubsApplicationsCreateResponse,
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
    return this.client.get<ClubsApplicationsCreateResponse>(
      `${this.endpoint}${clubId}/applications/${applicationId}/`,
    );
  }
  public async approveApplication(clubId: string, applicationId: string) {
    return this.client.post<ClubsApplicationsCreateResponse>(
      `${this.endpoint}${clubId}/applications/${applicationId}/approve/`,
      {},
    );
  }

  public async bulkApplicationsApprove(clubId: string, application_ids: string[]) {
    return this.client.post<ClubsApplicationsCreateResponse>(
      `${this.endpoint}${clubId}/applications/bulk-approve/`,
      { application_ids },
    );
  }

  public async bulkApplicationsReject(clubId: string, application_ids: string[]) {
    return this.client.post<ClubsApplicationsCreateResponse>(
      `${this.endpoint}${clubId}/applications/bulk-reject/`,
      { application_ids },
    );
  }

  public async rejectApplication(clubId: string, applicationId: string) {
    return this.client.post<ClubsApplicationsCreateResponse>(
      `${this.endpoint}${clubId}/applications/${applicationId}/reject/`,
      {},
    );
  }
}

export const applicationClient = new ClubsApplicationsClient();
