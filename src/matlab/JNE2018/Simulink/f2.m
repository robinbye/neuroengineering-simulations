function [f2_r,f2_theta_f2_phi] = f2(alpha,dalpha)
f2_r     =                           v_r^2 / r; 
f2_theta = 2 * sin(phi) * v_theta  * v_phi / cos(phi); 
f2_phi   =    -cos(phi) * sin(phi) * v_theta^2; 
end