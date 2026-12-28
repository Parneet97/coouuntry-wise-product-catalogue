import { RequestList } from "../../components/RequestList";
import { PageHeader } from "../../components/ui";
import { useAuth } from "../../lib/auth";

export default function MyRequests() {
  const { user } = useAuth();
  return (
    <>
      <PageHeader title="My requests"
        description={`Changes you asked for in ${user?.country?.name}, and what the Super Admin decided.`} />
      <RequestList reviewer={false} />
    </>
  );
}
