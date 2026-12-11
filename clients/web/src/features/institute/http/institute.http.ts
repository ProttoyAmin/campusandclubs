import { BaseClient, endpoints } from "@/settings/api";
import type {
  InstitutesListResponse,
  ClaimAffiliateRequest,
  PatchedInstituteDetailRequest,
} from "@campus/api";
import type { AxiosResponse, AxiosInstance } from "axios";

class InstituteClient extends BaseClient<
  InstitutesListResponse,
  any,
  PatchedInstituteDetailRequest
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.institutes.base, client);
  }

  //   use comma separated valeus for fields. eg. code,name,etc
  async list_institutes(
    fields?: string,
  ): Promise<AxiosResponse<InstitutesListResponse>> {
    const response = await this.client.get<InstitutesListResponse>(
      `${this.endpoint}?fields=${fields}`,
    );
    return response;
  }

  async claimAffiliation(data: ClaimAffiliateRequest): Promise<AxiosResponse> {
    const response = await this.client.post(`${this.endpoint}claim/`, data);
    return response;
  }

  // async verifyAffiliation(data: UserTypeRequestWritable): Promise<AxiosResponse> {
  //     const response = await this.client.post(`${this.endpoint}verify/`, data);
  //     return response;
  // }
}

export const instituteClient = new InstituteClient();
