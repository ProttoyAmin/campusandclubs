import type { MembershipPeriod } from "./admin";
export interface Rank {
  top: number;
  total: number;
}

export interface MemberRole {
  id: string;
  name: string;
  color: string | null;
  is_default: boolean;
  is_everyone: boolean;
  rank: Rank;
  permissions: string[];
}

export interface MemberPermission {
  id: number;
  codename: string;
  name: string;
  weight: number;
}

export interface MemberDepartment {
  id: string;
  name: string;
  description: string;
  is_head: boolean;
  joined_at: string;
}

export interface MemberAcademicProfile {
  student_id: string;
  employee_id: string;
  designation: string;
  semester: number | null;
  batch: number | null;
  graduation_year: number | null;
  joined_institute_at: string | null;
  department: { id: string; name: string; code: string | null } | null;
  /** Only present when viewing your own membership */
  academic_email?: string | null;
  /** Only present when viewing your own membership */
  cgpa?: string | null;
}

export interface MemberAffiliation {
  id: number;
  role: string;
  status: string;
  is_active: boolean;
  verified_at: string | null;
  institute: {
    id: string;
    name: string;
    code: string | null;
    country: string;
    logo: string | null;
    website: string | null;
    is_verified: boolean;
  };
  academic_profile: MemberAcademicProfile | null;
}

export interface MemberDetail {
  id: number;
  joined_at: string;
  joined_method: string;
  is_owner: boolean;
  rank: Rank;
  user: {
    id: string;
    username: string;
    email: string | null;
    avatar: string | null;
    status: string;
    is_private: boolean;
  };
  primary_role: { id: string; name: string; color: string | null } | null;
  roles: MemberRole[];
  everyone_role: MemberRole | null;
  permissions: MemberPermission[];
  departments: MemberDepartment[];
  affiliations: MemberAffiliation[];
  /** Every stay in the club, newest first (rejoins after leaving or a kick). */
  periods?: MembershipPeriod[];
}

export interface MemberDetailResponse {
  success: boolean;
  message: string;
  data: MemberDetail;
}
