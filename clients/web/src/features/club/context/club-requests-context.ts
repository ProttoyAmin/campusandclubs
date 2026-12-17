import { useOutletContext } from "react-router-dom";
import type { Applications } from "../http/applications.http";

type ClubRequestsOutletContext = {
    /** undefined while loading. */
    applications: Applications[] | undefined
};

export function useClubRequestsOutlet() {
    return useOutletContext<ClubRequestsOutletContext>();
}