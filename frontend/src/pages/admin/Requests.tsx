import { RequestList } from "../../components/RequestList";
import { PageHeader } from "../../components/ui";

export default function Requests() {
  return (
    <>
      <PageHeader title="Review requests"
        description="Country admins ask for changes; nothing goes live until you approve it." />
      <RequestList reviewer />
    </>
  );
}
