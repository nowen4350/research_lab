import Std.Tactic

namespace Worlds

-- Start a period with an old queue. Arrivals are available before service.
def serve (old incoming slots : Nat) := min (old + incoming) slots

def left (old incoming slots : Nat) := old + incoming - serve old incoming slots

theorem balance (q a k : Nat) :
    left q a k + serve q a k = q + a := by
  unfold left serve
  omega

-- The internal handoff cancels. The two queues can be audited as one.
theorem connect (q r a k m : Nat) :
    left q a k + left r (serve q a k) m + serve r (serve q a k) m = q + r + a := by
  have h := balance q a k
  have g := balance r (serve q a k) m
  omega

-- Empty queues, same-period service. A shared reviewer can cap two teams.
theorem saturated (x y moreX moreY review : Nat)
    (full : review ≤ x + y) (hx : x ≤ moreX) (hy : y ≤ moreY) :
    serve 0 (x+y) review = serve 0 (moreX+moreY) review := by
  unfold serve
  omega

-- Scaled scenario losses. Paying a fixed prevention cost in selected
-- scenarios after a free, perfect observation cannot increase total loss.
theorem information (a b cost : Nat) :
    min a cost + min b cost ≤ min (a+b) (cost+cost) := by
  omega

-- Scale mean lead times by their common success probability.
-- Feedback is paid only for rejected units. r is a percentage.
def scaled (queue transit feedback r : Nat) := 100 * (queue + transit) + r * feedback

theorem distance_switch (q₁ q₂ t₁ t₂ feedback r : Nat) :
    scaled q₂ t₂ feedback r < scaled q₁ t₁ feedback r ↔ q₂ + t₂ < q₁ + t₁ := by
  unfold scaled
  omega

end Worlds
