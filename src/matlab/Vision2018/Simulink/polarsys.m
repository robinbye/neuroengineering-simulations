function dxdt = polarsys(x)
r       = x(1);
theta   = x(2);
phi     = x(3);
v_r     = x(4);
v_theta = x(5);
v_phi   = x(6);
dxdt    = zeros(6,1);
dxdt(1) = v_r;
dxdt(2) = v_theta;
dxdt(3) = v_phi;
dxdt(4) = v_r^2 / r; % f_r
dxdt(5) = 2 * sin(phi) * v_theta * v_phi / cos(phi); % f_theta
dxdt(6) = -cos(phi) * sin(phi) * v_theta^2; % f_phi
end