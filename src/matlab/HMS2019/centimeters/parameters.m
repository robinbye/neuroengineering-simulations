% Physical parameters
l1 = 30; %0.30;      % m, length of upper arm
l2 = 34.5; %0.345;     % m, length of forearm
m1 = 2.52;      % kg, mass of upper arm
m2 = 2.07;      % kg, mass of forearm
a1 = 14.2; %0.142;     % m, distance to centre of mass of upper arm
a2 = 22.5; %0.225;     % m, distance to centre of mass of forearm
I1x = 190; %0.019;    % kg m^2, moment of inertia of upper arm
I2x = 210; %0.021;    % kg m^2, moment of inertia of forearm

% Derived auxiliary parameters
I1 = I1x + m1 * a1^2 + m2 * l1^2;
I3 = I2x + m2 * a2^2;
I5 = m2 * l1 * a2;

% Initial position
x0 = 0.0 % cm
y0 = 33 % cm
