function xy = theta2xy(l1,l2,theta)

% Extract angles and angular velocities from input vector theta
theta1 = theta(1);
theta2 = theta(2);
theta1dot = theta(3);
theta2dot = theta(4);

% Calculate positions x and y
x = l1 * cos(theta1) + l2 * cos(theta1 + theta2);
y = l1 * sin(theta1) + l2 * sin(theta1 + theta2);
    
% Calculate velocities xdot and ydot
xdot = -l1 * sin(theta1) * theta1dot ...
       -l2 * sin(theta1 + theta2) * (theta1dot + theta2dot);
ydot = l1 * cos(theta1) * theta1dot + ...
       l2 * cos(theta1 + theta2) * (theta1dot + theta2dot);

% Return vector
xy = [x; y; xdot; ydot];