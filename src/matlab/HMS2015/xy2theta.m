function theta = xy2theta(l1,l2,xy)
% Function to calculate angles and angular velocities of two-link arm
% based on lengths l1 and l2, end effector position x and y, and
% derivatives of x and y

%% Extract positions x, y and velocities xdot, ydot from input vector
x = xy(1);
y = xy(2);
xdot = xy(3);
ydot = xy(4);

%% Calculate angles from l1, l2, x, and y
d = sqrt(x^2 + y^2);
theta1 = atan2(y,x) - acos( (d^2 + l1^2 - l2^2) / (2 * l1 * d) );
theta2 = pi - acos( (l1^2 + l2^2 - d^2) / (2 * l1 * l2) );

%% Calculate angular velocities from angles and xydot -- NEW
    
% Formula F: xydot = A * thetadot => thetadot = inv(A) * xydot
xydot = [xdot; ydot];
A = zeros(2,2);
A(1,1) = -l1 * sin(theta1) - l2 * sin(theta1 + theta2);
A(1,2) = -l2 * sin(theta1  + theta2);
A(2,1) =  l1 * cos(theta1) + l2 * cos(theta1 + theta2);
A(2,2) =  l2 * cos(theta1 + theta2);
thetadot = inv(A) * xydot;
theta1dot = thetadot(1);
theta2dot = thetadot(2);

%% Calculate theta3 and theta4 -- OLD, likely wrong/not needed

% Megan's formula
theta3 = ...
    pi/2 - theta1 - acos( (l1^2 + d^2 - l2^2) / (2 * l1 * d ));

% Robin's formula
% theta3 = ...
%     pi/2 - theta1 - theta2 + ...
%     acos( (l2^2 + d^2 - l1^2) / (2 * l2 * d ));

theta4 = theta1 + theta2 - pi/2;

% Initial velocity vectors (does not work...)
theta1dot_old = cos(-theta3);
theta2dot_old = cos(theta4);

%% Return calculated values
theta = [theta1; theta2; theta1dot; theta2dot; theta3; theta4];
