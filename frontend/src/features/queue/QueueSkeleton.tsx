import { Card } from "../../components/Card";
import { Skeleton } from "../../components/Skeleton";

export function QueueSkeleton() {
  return (
    <div className="space-y-4" aria-label="Loading queue items">
      {[0, 1, 2].map((i) => (
        <Card key={i} className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-obsidian-border-subtle bg-obsidian-inset px-4 py-2.5">
            <div className="flex items-center gap-2">
              <Skeleton className="h-4 w-8" />
              <Skeleton className="h-5 w-16" />
              <Skeleton className="h-4 w-24" />
            </div>
            <Skeleton className="h-5 w-28" />
          </div>
          <div className="grid grid-cols-1 divide-y divide-obsidian-border-subtle lg:grid-cols-12 lg:divide-x lg:divide-y-0">
            <div className="space-y-3 p-4 lg:col-span-6">
              <Skeleton className="h-5 w-44" />
              <Skeleton className="h-20 w-full" />
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                {Array.from({ length: 6 }).map((_, idx) => (
                  <Skeleton key={idx} className="h-10 w-full" />
                ))}
              </div>
            </div>
            <div className="space-y-3 p-4 lg:col-span-6">
              <Skeleton className="h-7 w-48" />
              <Skeleton className="h-24 w-full" />
              <div className="flex justify-between pt-2">
                <Skeleton className="h-9 w-24" />
                <Skeleton className="h-9 w-28" />
              </div>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
