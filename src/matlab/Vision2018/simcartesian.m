function gtgdata = simcartesian(varargin)

%% Function for generating 3D GTG geodesics using cartesian coordinates
%
% Author: Robin T. Bye
% Last updated: 25 April 2018
% Simulator scenarios:
% B1: phi_i   =  0, theta_i = 0, inc, ..., 180
% B2: theta_i =  0, phi_i   = 0, inc, ..., 180
% B3: theta_i = 90, phi_i   = 0, inc, ..., 180
% B4: phi_i   = 45, theta_i = 0, inc, ..., 180

% Notes: Increase M or tfinal in tfs for longer geodesics

%% Fixed simulator configuration parameters

% Scale factor for velocities
Mx = 1;
My = 1;
Mz = 1;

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
    ts    = 0.05; % Sample time
    tf    = 3.40; % Final time
    
    % Simulation case
    caseB = 'B1';
    
else
    r0 = varargin{1};
    theta0 = varargin{2};
    phi0 = varargin{3};
    ts = varargin{4};
    tf = varargin{5};
    caseB = varargin{6};
end

% Equivalent initial position in Cartesian coordinates
x0 = round(r0*cos(phi0)*cos(theta0),8) % get exactly 0, eg cos(pi/2) == 6.12e-17
y0 = r0*cos(phi0)*sin(theta0)
z0 = r0*sin(phi0)

% Check that we get back original r0, theta0, phi0 from above transform
r0check = sqrt(x0^2 + y0^2 + z0^2)
theta0check = atan(y0/x0)
phi0check = atan(sqrt(x0^2+y0^2)/z0)


%% Simulation

% Storage
X      = [];
Y      = [];
Z      = [];
VX0    = [];
VY0    = [];
VZ0    = [];
VX     = [];
VY     = [];
VZ     = [];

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
    v_x0  = Mx * cos(phi_i) * cos(theta_i);
    v_y0  = My * cos(phi_i) * sin(theta_i);
    v_z0  = Mz * sin(phi_i);
    
    % Initial state
    xx0   = zeros(1,6);
    xx0(1) = x0;
    xx0(2) = y0;
    xx0(3) = z0;
    xx0(4) = v_x0;
    xx0(5) = v_y0;
    xx0(6) = v_z0;
    
    % Solve ODEs
    opts = odeset('RelTol',1e-5,'AbsTol',1e-6);
    [tout, xout] = ode23s(@cartsys, tspan, xx0, opts);
    
    % Time response cartesian
    xs   = xout(:,1);
    ys   = xout(:,2);
    zs   = xout(:,3);
    v_xs = xout(:,4);
    v_ys = xout(:,5);
    v_zs = xout(:,6);
    
    % Save data
    X  = [X, xs];
    Y  = [Y, ys];
    Z  = [Z, zs];
    VX0 = [VX0, v_x0];
    VY0 = [VY0, v_y0];
    VZ0 = [VZ0, v_z0];
    VX = [VX, v_xs];
    VY = [VY, v_ys];
    VZ = [VZ, v_zs];
    
end

%% Output
gtgdata = {X,Y,Z,VX0,VY0,VZ0,VX,VY,VZ};

%% System equations
function dxdt = cartsys(t,xx)
    x   = xx(1);
    y   = xx(2);
    z   = xx(3);
    v_x = xx(4);
    v_y = xx(5);
    v_z = xx(6);
    dxdt    = zeros(6,1);
    dxdt(1) = v_x;
    dxdt(2) = v_y;
    dxdt(3) = v_z;
    dxdt(4) = ( x * (v_x^2 - v_y^2 - v_z^2) + ...
        2 * v_x * (y * v_y + z * v_z) ) / (x^2 + y^2 + z^2); % f_x
    dxdt(5) = ( y * (v_y^2 - v_x^2 - v_z^2) + ...
        2 * v_y * (x * v_x + z * v_z) ) / (x^2 + y^2 + z^2); % f_y
    dxdt(6) = ( z * (v_z^2 - v_x^2 - v_y^2) + ...
        2 * v_z * (x * v_x + y * v_y) ) / (x^2 + y^2 + z^2); % f_z
end


end













