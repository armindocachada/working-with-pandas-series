from wind_tunnel import Wing, simulate
wing = Wing.from_csv("blunt.csv")
run = simulate(wing)
run.animate("wake.mp4")
