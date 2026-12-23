function gtgdata = simspherical(varargin)

%% Function for generating 3D GTG geodesics using spherical coordinates
%
% Author: Robin T. Bye
% Last updated: 24 April 2018
% Simulator scenarios:
% B1: phi_i   =  0, theta_i = 0, inc, ..., 180
% B2: theta_i =  0, phi_i   = 0, inc, ..., 180
% B3: theta_i = 90, phi_i   = 0, inc, ..., 180

%% Fixed simulator configuration parameters

% Scale factor for velocities
M = 1;

% Initial directions of alphadot(0)
inc    = 10;          % Increment in degrees
final  = 350;         % Last angle
angles = 0:inc:final; % Initial angles

% Start time of simulation
t0 = 0.0;

%% Variable simulator configuration parameters

% Default
if nargin == 0
    
    % Initial position alpha(0) in spherical coordinates
    r0     = 1.0;
    theta0 = pi/2;
    phi0   = 0;
    
    % Simulation sampling time and final time
    ts    = 0.05;            % Sample time
    tf    = 3.4;           % Final time
    
    % Simulation case
    caseB = 'B1';
% From input argument   
else
    r0 = varargin{1};
    theta0 = varargin{2};
    phi0 = varargin{3};
    ts = varargin{4};
    tf = varargin{5};
    caseB = varargin{6};
end


%% Simulation

% Storage
X      = [];
Y      = [];
Z      = [];
VX0    = [];
VY0    = [];
VZ0    = [];
R      = [];
THETA  = [];
PHI    = [];
VR     = [];
VTHETA = [];
VPHI   = [];


% Set final time and time span
tspan = t0:ts:tf;

% Simulate for various combinations of initial angles
for i=1:length(angles)
   
    switch caseB
        case 'B1'
            theta_i = angles(i) * 2 * pi / 360;
            phi_i   = 0;
        case 'B2'
            theta_i = 0;
            phi_i   = angles(i) * 2 * pi / 360;
        otherwise
            theta_i = angles(i) * 2 * pi / 360;
            phi_i   = 0;
    end
    
    % Set initial cartesian velocities
    v_x0  = M * cos(phi_i) * cos(theta_i);
    v_y0  = M * cos(phi_i) * sin(theta_i);
    v_z0  = M * sin(phi_i);
   
    % Initial spherical velocities 
    % Change variable names later:
    % v_r0     -> rdot0
    % v_theta0 -> thetadot0
    % v_phi0   -> phidot0 
    % Peter's updated version
    v_r0 = v_y0;
    v_theta0 = -v_x0/(r0 * cos(phi0));
    v_phi0 = v_z0/r0;
    
    % Initial state
    x0    = zeros(1,6);
    x0(1) = r0;
    x0(2) = theta0;
    x0(3) = phi0;
    x0(4) = v_r0;
    x0(5) = v_theta0;
    x0(6) = v_phi0;
    
    % Solve ODEs
    opts = odeset('RelTol',1e-5,'AbsTol',1e-6);
    [tout, xout] = ode23s(@sphericalsys, tspan, x0, opts);
    
    % Time response spherical coordinates
    rs       = xout(:,1);
    thetas   = xout(:,2);
    phis     = xout(:,3);
    v_rs     = xout(:,4);
    v_thetas = xout(:,5);
    v_phis   = xout(:,6);
    
    % Time response Euclidean coordinates
    xs = rs .* cos(thetas) .* cos(phis);
    ys = rs .* sin(thetas) .* cos(phis);
    zs = rs .* sin(phis);
    
    % Save data
    X      = [X, xs];
    Y      = [Y, ys];
    Z      = [Z, zs];
    VX0 = [VX0, v_x0];
    VY0 = [VY0, v_y0];
    VZ0 = [VZ0, v_z0];
    R      = [R, rs];
    THETA  = [THETA, thetas];
    PHI    = [PHI, phis];
    VR     = [VR, v_rs];
    VTHETA = [VTHETA, v_thetas];
    VPHI   = [VPHI, v_phis];
   
end

%% Output
gtgdata = {X,Y,Z,VX0,VY0,VZ0,R,THETA,PHI,VR,VTHETA,VPHI};

%% Spherical system equations
function dxdt = sphericalsys(t,x)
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

end