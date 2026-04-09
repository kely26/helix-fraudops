import { TransactionsWorkspace } from "@/components/transactions/transactions-workspace";
import { getServerTransactions } from "@/services/server/monitoring-service";

export default async function TransactionsPage() {
  const transactions = await getServerTransactions(
    "page=1&page_size=25&sort_by=occurred_at&sort_order=desc"
  );

  return <TransactionsWorkspace initialTransactions={transactions} />;
}
