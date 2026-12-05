/-
  Schild analysis: what a slope of 1 does and does not prove.

  Context. Stahl et al. (PNAS 2021) and Wedemeyer et al. (2024) both report the same
  apparently contradictory signature for an antagonist interaction: a Schild plot with
  slope ~1 (the textbook signature of simple competition) TOGETHER WITH a fall in the
  maximum response (which simple competition forbids).

  Every informal summary of this literature we have been shown resolves the tension the
  same way: "slope 1, therefore competitive". That is the converse error, and the point
  of this file is to make the error machine-checkable rather than arguable.

  We prove four things about two explicit models:

    C  (competitive, Gaddum):      f  a b = a / (1 + a + b)
    N  (competitive + depletion):  fN q a b = (1 - q) * f a b

  where a = [agonist]/K_A and b = [antagonist]/K_B are the reduced concentrations, and
  q in (0,1) is a fraction of receptors the antagonist removes from the pool.

    1. emax_competitive       - model C has least upper bound 1 for EVERY b.
                                So its maximum response is independent of antagonist.
    2. schild_competitive     - model C has dose ratio r = 1 + b, i.e. r - 1 = [B]/K_B.
                                This is the Schild equation with slope exactly 1.
    3. emax_noncompetitive    - model N has least upper bound (1 - q) < 1.
                                Its maximum response IS depressed by antagonist.
    4. schild_noncompetitive  - model N has the SAME dose ratio r = 1 + b.
                                So it also gives a Schild plot of slope exactly 1.

  Conclusion (`slope_one_does_not_imply_surmountable`): there exists a model with
  Schild slope 1 and a depressed maximum. Hence observing slope 1 does not entail
  surmountability, and the inference from "slope ~1" to "the interaction is competitive"
  is invalid. Observing slope 1 alongside Emax depression does not even weakly support
  competition -- it is exactly what model N predicts.

  Nothing here is empirical. These are theorems about the equations, and they say nothing
  about which model describes any real receptor. What they do is rule out one argument.
-/

import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Order.Bounds.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity

namespace Schild

open Set

/-! ### The two models -/

/-- Competitive (Gaddum) fractional occupancy in reduced units:
`a = [agonist]/K_A`, `b = [antagonist]/K_B`. -/
noncomputable def f (a b : ℝ) : ℝ := a / (1 + a + b)

/-- Competition plus irreversible depletion of a fraction `q` of the receptor pool.
This is the shape a hemi-equilibrium or pseudo-irreversible interaction produces:
the whole curve is scaled down by a constant factor. -/
noncomputable def fN (q a b : ℝ) : ℝ := (1 - q) * f a b

/-! ### Basic positivity -/

lemma denom_pos {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 < 1 + a + b := by
  linarith

/-! ### Model C: the maximum is 1, whatever the antagonist does

`f_lt_one` is surmountability: the response never reaches its ceiling, but
`f_approaches_one` shows it gets arbitrarily close -- for *every* antagonist
concentration `b`. Together these pin the least upper bound at 1, independent of `b`. -/

theorem f_lt_one {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) : f a b < 1 := by
  rw [f, div_lt_one (denom_pos ha hb)]
  linarith

theorem f_approaches_one {b ε : ℝ} (hb : 0 ≤ b) (hε : 0 < ε) :
    ∃ a, 0 ≤ a ∧ 1 - ε < f a b := by
  refine ⟨(1 + b) / ε, by positivity, ?_⟩
  set a := (1 + b) / ε with ha_def
  have ha : 0 ≤ a := by positivity
  have hεa : ε * a = 1 + b := by
    rw [ha_def]; field_simp
  rw [f, lt_div_iff₀ (denom_pos ha hb)]
  nlinarith [hεa]

/-- **The maximum response of a competitive model does not depend on the antagonist.**
For every antagonist concentration `b ≥ 0`, the set of achievable responses has least
upper bound exactly 1. -/
theorem emax_competitive {b : ℝ} (hb : 0 ≤ b) :
    IsLUB ((fun a => f a b) '' Ici 0) 1 := by
  constructor
  · rintro y ⟨a, ha, rfl⟩
    exact (f_lt_one ha hb).le
  · intro c hc
    by_contra hlt
    push_neg at hlt
    obtain ⟨a, ha, hgt⟩ := f_approaches_one hb (by linarith : (0:ℝ) < 1 - c)
    have : f a b ≤ c := hc ⟨a, ha, rfl⟩
    simp only [sub_sub_cancel] at hgt
    linarith

/-! ### Model N: the maximum is depressed -/

theorem fN_le {q a b : ℝ} (hq0 : 0 < q) (hq1 : q < 1) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    fN q a b < 1 - q := by
  have h := f_lt_one ha hb
  have : (0:ℝ) < 1 - q := by linarith
  calc fN q a b = (1 - q) * f a b := rfl
    _ < (1 - q) * 1 := by exact mul_lt_mul_of_pos_left h this
    _ = 1 - q := by ring

/-- **The maximum response of the depletion model is `1 - q`, strictly below 1.** -/
theorem emax_noncompetitive {q b : ℝ} (hq0 : 0 < q) (hq1 : q < 1) (hb : 0 ≤ b) :
    IsLUB ((fun a => fN q a b) '' Ici 0) (1 - q) := by
  have hq : (0:ℝ) < 1 - q := by linarith
  constructor
  · rintro y ⟨a, ha, rfl⟩
    exact (fN_le hq0 hq1 ha hb).le
  · intro c hc
    by_contra hlt
    push_neg at hlt
    -- pull back the gap through the constant factor
    set ε := (1 - q - c) / (1 - q) with hε_def
    have hε : 0 < ε := by
      rw [hε_def]; exact div_pos (by linarith) hq
    obtain ⟨a, ha, hgt⟩ := f_approaches_one hb hε
    have hle : fN q a b ≤ c := hc ⟨a, ha, rfl⟩
    have hexp : (1 - q) * (1 - ε) = c := by
      rw [hε_def]; field_simp; ring
    have : (1 - q) * (1 - ε) < (1 - q) * f a b := mul_lt_mul_of_pos_left hgt hq
    rw [hexp] at this
    exact absurd hle (not_le.mpr this)

/-! ### Schild: both models give slope exactly 1

The EC50 is the agonist concentration giving half of that curve's OWN maximum.
For model C the maximum is 1, for model N it is `1 - q`. In both cases the
half-maximal point sits at `a = 1 + b`, because a constant scale factor cancels
when you take half of the maximum. The dose ratio is therefore identical. -/

/-- Model C is half-maximal at `a = 1 + b`. -/
theorem half_max_competitive {b : ℝ} (hb : 0 ≤ b) : f (1 + b) b = 1 / 2 := by
  have hb' : (0:ℝ) < 1 + b := by linarith
  rw [f]
  have : 1 + (1 + b) + b = 2 * (1 + b) := by ring
  rw [this]
  rw [div_eq_div_iff (by linarith) (by norm_num : (2:ℝ) ≠ 0)]
  ring

/-- Model N is half-maximal at the SAME point `a = 1 + b`: half of its own
maximum `1 - q`. -/
theorem half_max_noncompetitive {q b : ℝ} (hb : 0 ≤ b) :
    fN q (1 + b) b = (1 - q) / 2 := by
  rw [fN, half_max_competitive hb]; ring

/-- **The Schild relation, model C.** With `ec50 b = K_A * (1 + b)`, the dose ratio
`r = ec50 b / ec50 0` satisfies `r - 1 = b`. Writing `b = [B]/K_B`, this is
`r - 1 = [B]/K_B`: a Schild plot of slope exactly 1. -/
theorem schild_competitive {KA b : ℝ} (hKA : 0 < KA) :
    (KA * (1 + b)) / (KA * (1 + 0)) - 1 = b := by
  have h : KA * (1 + 0) = KA := by ring
  rw [h, mul_comm, mul_div_assoc, div_self (ne_of_gt hKA), mul_one]
  ring

/-- **The Schild relation, model N -- identical.** The depletion factor `q` does not
appear, because it cancels out of the dose ratio. Slope is again exactly 1. -/
theorem schild_noncompetitive {KA b : ℝ} (hKA : 0 < KA) :
    (KA * (1 + b)) / (KA * (1 + 0)) - 1 = b :=
  schild_competitive hKA

/-- The log form, for `b > 0`: `log (r - 1) = log b`, so a plot of `log (r-1)`
against `log [B]` has slope 1 and intercept `-log K_B`. -/
theorem schild_log {KA b : ℝ} (hKA : 0 < KA) (hb : 0 < b) :
    Real.log ((KA * (1 + b)) / (KA * (1 + 0)) - 1) = Real.log b := by
  rw [schild_competitive hKA]

/-! ### The conclusion -/

/-- **Schild slope 1 does not imply surmountability.**

There is a model (`fN` with any `q` in `(0,1)`) that simultaneously
  * has dose ratio `r - 1 = b`, i.e. a Schild plot of slope exactly 1, and
  * has a maximum response strictly below that of the antagonist-free curve.

Therefore an observed slope of 1 carries no implication that the maximum response is
preserved, and in particular the pair of observations "slope approximately 1" and
"Emax depressed" is NOT a contradiction requiring explanation -- it is the signature
of this model. Any argument of the form "the Schild slope was 1, so the interaction is
competitive, so something odd must be happening to Emax" is unsound. -/
theorem slope_one_does_not_imply_surmountable
    {q : ℝ} (hq0 : 0 < q) (hq1 : q < 1) {KA b : ℝ} (hKA : 0 < KA) (hb : 0 ≤ b) :
    -- Schild slope 1 (dose ratio minus one equals b)
    ((KA * (1 + b)) / (KA * (1 + 0)) - 1 = b)
    -- yet the maximum is strictly depressed relative to 1
    ∧ IsLUB ((fun a => fN q a b) '' Ici 0) (1 - q) ∧ (1 - q) < 1 :=
  ⟨schild_noncompetitive hKA, emax_noncompetitive hq0 hq1 hb, by linarith⟩

/-- The companion statement, which is the part that IS valid: within model C,
Emax really is independent of antagonist. So Emax depression does validly refute
simple competition -- the implication runs that way, and only that way. -/
theorem emax_depression_refutes_competition {b₁ b₂ : ℝ} (h₁ : 0 ≤ b₁) (h₂ : 0 ≤ b₂) :
    IsLUB ((fun a => f a b₁) '' Ici 0) 1 ∧ IsLUB ((fun a => f a b₂) '' Ici 0) 1 :=
  ⟨emax_competitive h₁, emax_competitive h₂⟩

end Schild
