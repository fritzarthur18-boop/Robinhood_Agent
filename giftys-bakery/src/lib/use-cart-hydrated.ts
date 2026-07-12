import { useSyncExternalStore } from "react";
import { useCartStore } from "@/lib/cart-store";

export function useCartHydrated() {
  return useSyncExternalStore(
    (callback) => useCartStore.persist.onFinishHydration(callback),
    () => useCartStore.persist.hasHydrated(),
    () => false
  );
}
