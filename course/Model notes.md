# What the wing comparison can show

## The answer under these assumptions

The model is for isolated, planar, untwisted wings in attached flow. At a given positive lift, speed, air density and span, an elliptical distribution of lift along the span minimizes induced drag in classical lifting-line theory. An outline and a lift distribution are different things. Twist and section choices can also change the distribution. See [NASA Glenn on induced drag](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/induced-drag-coefficient/) and [the ICAS analysis of lift distributions, section 4.3](https://www.icas.org/icas_archive/ICAS2020/data/papers/ICAS2020_0253_paper.pdf#page=11).

The wing model uses the same profile-drag law for every design at equal lift coefficient. That makes the lower induced drag carry through to lower modelled total drag. A different section, surface, Reynolds number, twist or stall behaviour could change the comparison. Model-derived data cannot independently prove the theory used to generate them. Never use this study to rank actual aircraft.

At 20 m/s and 47.04 N of lift, all three designs have a lift coefficient of 0.60. The required angle varies, even though the target lift is fixed.

| Planform | Model angle | Span efficiency | Induced drag | Model total drag | Mean from 10 noisy passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rectangular | 5.106° | 0.93667 | 1.199 N | 2.623 N | 2.625 N |
| Tapered | 4.909° | 0.98642 | 1.138 N | 2.562 N | 2.559 N |
| Elliptical | 4.839° | 1.00000 | 1.123 N | 2.547 N | 2.548 N |

The tapered and elliptical means differ by 0.0109 N, roughly 0.43% of the elliptical mean. The standard deviation of their ten paired differences is 0.0215 N. Two passes favour the tapered shape. The small difference is useful for teaching variability. The imposed noise is hypothetical and gives no accuracy guarantee for real equipment.

## Calculation

- Assumed common span b = 1.6 m, projected area S = 0.32 m², aspect ratio b²/S = 8 and density ρ = 1.225 kg/m³. The normalized taper uses the proportions of the teaching graphic. The dimensions describe classroom models.
- Let z equal absolute distance from the centre divided by half-span. Chord in units of S/b is 1 for the rectangle, 1.4 − 0.8z for the taper and (4/π)√(1 − z²) for the ellipse. The tapered tip is 3/7 of the root chord. The lifting line is straight. Section slope is 2π per radian and zero lift occurs at −2° for the assumed common section.
- **wing_model.py** solves a linear lifting-line system with 64 odd harmonics over a half wing. For a unit incidence above zero lift, the lift slope is π AR A₁. Span efficiency is A₁² divided by the sum of n Aₙ². Both quantities follow from planform geometry. The method follows [Prandtl lifting-line theory](https://www-mdp.eng.cam.ac.uk/web/library/enginfo/aerothermal_dvd_only/aero/liftline/liftline.html).
- **Forces.** Dynamic pressure q = ρ V²/2. Lift coefficient CL is the computed lift slope times radians above zero lift. Lift = q S CL. Induced drag = q S CL²/(π AR e). Assumed profile drag = q S (0.016 + 0.006 CL²). Their sum gives drag. The profile law and noise scales are chosen teaching assumptions. See [NASA Glenn’s lift equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/lift-equation/).
- **Limits.** The main sweep uses −2° to 10° in half-degree increments, 10–29 m/s and ten repeats. Linear attached flow is assumed throughout. No stall prediction, viscous boundary layer, transition, Reynolds-number dependence, fuselage, wind-tunnel walls, structural weight or engine effects are simulated. At low speeds and small chord lengths these omissions matter. The original 15-row introductory example is deliberately kept separate and includes higher angles.
- **Variation.** The seeded generator adds independent, bounded, zero-mean uniform noise with standard deviations 0.003 × |lift| + 0.012 N and 0.006 × drag + 0.003 N, then rounds to 0.001 N. It separately plants missing values, failed statuses, zero drag, duplicates, mixed units and one bad lookup key. The same noise rule applies to every planform. There is no per-design drag offset, sorting or resampling to force an order.

## From readings to comparisons

The original 15 rows are used only in Episodes 1 and 5. The new study starts with L IDs. The held-out project uses H IDs and its own speeds. A simulated failure at tapered 8° echoes the opening example. The numerical readings are from different studies.

1. In **data/wing_runs.csv**, remove exact export copies, check IDs, convert speeds and retain valid readings with confirmed geometry. Keep unresolved rows in the audit. At most one successful attempt is allowed per test.
2. Group by speed, repeat and design. Calculate target lift at each speed using target CL values 0.30, 0.45, 0.60 and 0.75. Within each setting all three shapes have exactly the same target lift.
3. In each increasing lift trace, find readings just below and above the target. Interpolate drag linearly in lift, using adjacent valid points no more than 1° apart. Never extrapolate. Keep only complete three-design groups. Linear interpolation is an estimate and can introduce small errors.
4. **data/matched_grid.csv** stores the two source run IDs and interpolation weight for every estimate. **data/matched_lift.csv** selects 20 m/s and 47.04 N for Episode 8. Extra digits allow auditing. The estimates are derived from the readings and cannot be counted again as additional trials.
5. This seed gives 800 complete groups at 80 speed-and-lift settings. Averaging ten passes at each setting, elliptical has the lowest mean in 73 and tapered in 7. These counts describe this grid and noise realization only. Several comparisons reuse data. They are not probabilities of winning.

## Verification and reproducibility

Run `python check_model.py` and `python match_lift.py` from the extracted folder. The checks integrate all three planform areas, verify the exact ideal ellipse solution, compare 64 with 128 odd harmonics, test the expected speed scaling at fixed CL, check the noise bounds for both batches and reconstruct every matched estimate from its two source records. The largest relative change in calculated slope or efficiency on doubling the resolution is below 0.0025%. This checks numerical consistency only. No physical calibration or CFD validation has been performed.

The earlier Blender visuals, 2D wake calculation and aircraft illustrations supply no force values. All v3 results are synthetic. A future 3D study would need its own geometry, flow conditions, numerical checks and source identifiers.
