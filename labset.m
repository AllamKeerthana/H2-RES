solar_power = 150
wind_power = 100
total_power = solar_power + wind_power;
disp(['Total Power Generated: ', num2str(total_power), ' W']);
a1  = 0.005
a2 = 0.008
b1 = 6.2
b2 = 6.8
c1 = 300
c2 = 200
P1_min = 100
P2_MIN = 50
p1_MAX = 400
P2_MAX = 300
% Calculate the power limits based on the given parameters
P1 = a1 * total_power + b1;
P2 = a2 * total_power + b2;
% Check if the calculated power values are within the specified limits
P1 = max(P1, P1_min);
P2 = max(P2, P2_MIN);
P1 = min(P1, p1_MAX);
P2 = min(P2, P2_MAX);
% Display the calculated power values
disp(['Calculated P1: ', num2str(P1), ' W']);
disp(['Calculated P2: ', num2str(P2), ' W']);
