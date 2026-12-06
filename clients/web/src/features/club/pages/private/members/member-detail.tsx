import { useParams } from "react-router-dom";
import { useClub } from "@/features/club/hooks/club.hooks";
import { useMemberDetail } from "@/features/club/hooks/membership.hooks";

const MemberDetail = () => {
  const { slug = "", username } = useParams();
  const clubQuery = useClub(slug);
  const memberQuery = useMemberDetail(clubQuery.data?.id, username);

  if (clubQuery.isLoading || memberQuery.isLoading) {
    return <p>loading..</p>;
  }

  if (clubQuery.isError || memberQuery.isError || !memberQuery.data) {
    const forbidden = memberQuery.error?.status === 403;
    return <p>{forbidden ? "Only club members can view member details." : "Member not found."}</p>;
  }

  return (
    <pre className="whitespace-pre-wrap break-all p-4 text-sm">
      {JSON.stringify(memberQuery.data, null, 2)}
    </pre>
  );
};

export default MemberDetail;
