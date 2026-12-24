export function StatusPanel({ message }: { message: string }) {
  return (
    <section className="panel w-full max-w-xl rounded-3xl p-8 text-center">
      <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Power Auction</p>
      <p className="display mt-3 text-3xl text-white">{message}</p>
    </section>
  );
}

export function StatusScreen({ message }: { message: string }) {
  return (
    <main className="page-shell grid flex-1 place-items-center">
      <StatusPanel message={message} />
    </main>
  );
}
