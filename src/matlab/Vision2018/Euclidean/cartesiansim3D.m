

%% Script for generating 3D GTG geodesics using cartesian coordinates
% Author: Robin T. Bye
% Last updated: 22 October 2017
% Simulator scenarios:
% B1: phi_i   =  0, theta_i = 0, inc, ..., 180
% B2: theta_i =  0, phi_i   = 0, inc, ..., 180
% B3: theta_i = 90, phi_i   = 0, inc, ..., 180
% B4: phi_i   = 45, theta_i = 0, inc, ..., 180

% Notes: Increase M or tfinal in tfs for longer geodesics


%% Figure 5: 
% Geodesics with horizontal initial velocity plane emanating from the 
% point alpha(0). The geodesics remain confined to the horizontal plane.
%
% Figure 5a:
% Case: B1
% alpha(0) = r(0) = 1, theta(0) = 90 deg, phi(0) = 0 deg 
%
% Figure 5b:
% Case: B1
% alpha(0) = r(0) = 5, theta(0) = 90 deg, phi(0) = 0 deg 

%% Figure 6: 
% Geodesics with initial velocity plane normal to radial line from the origin
%
% Figure 6a: alpha(0) with same height z=0 as the origin 
% Case: B2 
% alpha(0) = r(0) = 5, theta(0) = 90 deg, phi(0) = 0 deg
%
% Figure 6b: alpha(0) elevated by phi(0) = 45 deg
% Case: B2 
% alpha(0) = r(0) = 5, theta(0) = 90 deg, phi(0) = 45 deg

close all; clear variables;

%% Set settings for axes
axesSettings = 'equal'
% axesSettings = 'fov'

%% Set directory for plots
plotdir = './plots/';

% Create directory if it does not exist
if (exist(plotdir) ~= 7), mkdir(plotdir), end

%% Set scenario
caseB = 'B1';

%% Set initial conditions in xy-plane

% Specify initial position in spherical coordinates
r0 = 1
theta0 = pi/2
phi0   = 0

% Equivalent initial position in Cartesian coordinates
x0 = round(r0*cos(phi0)*cos(theta0),8) % get exactly 0, eg cos(pi/2) == 6.12e-17
y0 = r0*cos(phi0)*sin(theta0)
z0 = r0*sin(phi0)

% Check that we get back original r0, theta0, phi0 from above transform
r0check = sqrt(x0^2 + y0^2 + z0^2)
theta0check = atan(y0/x0)
phi0check = atan(sqrt(x0^2+y0^2)/z0)


% Scale factor for velocities
Mx = 1;
My = 1;
Mz = 1;

% Initial angles to simulate
inc    = 10;          % Increment in degrees
final  = 350;         % Last angle
angles = 0:inc:final; % Initial angles

%% Figure title and filenames

% Common title for plots
titlestringB1 = ...
    ['3D geodesics for $\theta(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, $\phi(0) = 0^{\circ}$, $r(0)=$' num2str(r0)];
titlestringB2 = ...
    ['3D geodesics for $\theta(0) = 0^{\circ}$, $\phi(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, $r(0)=$' num2str(r0)];
titlestringB3 = ...
    ['3D geodesics for $\theta(0) = 90^{\circ}$, $\phi(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, $r(0)=$' num2str(r0)];
titlestringB4 = ...
    ['3D geodesics for $\theta(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, $\phi(0) = 45^{\circ}$, $r(0)=$' num2str(r0)];

% Common prefix for filenames
figtitleB1 = 'CartesianScriptSim3D_B1';
figtitleB2 = 'CartesianScriptSim3D_B2';
figtitleB3 = 'CartesianScriptSim3D_B3';
figtitleB4 = 'CartesianScriptSim3D_B4';

%% Simulation times
t0    = 0.0;      % Initial time
ts    = 0.1;     % Sample time
tfs   = [r0*round(pi,2)]; % Final time

%% Simulation
for k = 1:length(tfs) % Simulate for various durations tf
    
    % Storage for simulation data
    VX    = [];
    VY    = [];
    VZ    = [];
    X     = [];
    Y     = [];
    Z     = [];
    
    % Set final time and time span
    tf = tfs(k);
    tspan = t0:ts:tf;
    
    % Simulate for various combinations of initial angles
    for i=1:length(angles)
        
        switch caseB
            case 'B1'
                theta_i = angles(i) * 2 * pi / 360;
                phi_i   = 0;
                titlestring = titlestringB1;
                figtitle = figtitleB1;
            case 'B2'
                theta_i = 0;
                phi_i   = angles(i) * 2 * pi / 360;
                titlestring = titlestringB2;
                figtitle = figtitleB2;
            case 'B3'
                theta_i = 90 * 2 * pi / 360;
                phi_i   = angles(i) * 2 * pi / 360;
                titlestring = titlestringB3;
                figtitle = figtitleB3;
            case 'B4'
                theta_i = angles(i) * 2 * pi / 360;
                phi_i   = 45 * 2 * pi / 360;
                titlestring = titlestringB4;
                figtitle = figtitleB4;
            
            otherwise
                theta_i = angles(i) * 2 * pi / 360;
                phi_i   = 0;
                titlestring = titlestringB1;
                figtitle = figtitleB1;
        end   
        
        % Set initial velocities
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
        VX = [VX, v_xs];
        VY = [VY, v_ys];
        VZ = [VZ, v_zs];
    end
    
    %% Plots
    
    % Close all open figures
    close all
    
    % Plot all trajectories
    figure
    [rows,cols] = size(X);
    for i=1:cols
        plot3(X(:,i),Y(:,i),Z(:,i),'k')
        hold on
        plot3(X(:,i),Y(:,i),Z(:,i),'o','MarkerSize',2, ...
            'MarkerEdgeColor','none', 'MarkerFaceColor','k')
    end
    grid on
    
    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')
   
    
        % Set box size for figures
    switch axesSettings
        case 'equal' 
            axis equal
            grid minor 
        case 'fov'
            sq = 6;
            xticks((-sq:sq))
            yticks((0:sq))
            zticks((0:sq))
            axis([-sq sq 0 sq 0 sq])
            ax = gca;
            ax.XTickMode = 'manual';
            ax.YTickMode = 'manual';
            ax.ZTickMode = 'manual';
            ax.XLimMode = 'manual';
            ax.YLimMode = 'manual';
            ax.ZLimMode = 'manual';
            grid minor

% Fig 7b
fig7b = plotsingle(gtgdata7b,caseB,axesdim,perspective,r0,dk);

    end
      
    % Convert decimal point to underscore in string for final time
    tf_s = num2str(tf);
    tf_s(tf_s == '.') = '_';
    
    r0_s = num2str(round(r0,2));
    r0_s(r0_s == '.') = '_';
    
    % Print plot to pdf
    fig = gcf;
    fig.PaperUnits = 'centimeters';
    fig.PaperPosition = [0 0 20 20];
    print([plotdir figtitle '_3D_tf' tf_s '_r' r0_s],'-dpdf','-r300')
    
    % Save figure as Matlab fig file
    saveas(gcf, [plotdir figtitle '_3D_tf' tf_s '_r' r0_s], 'fig')
    
    % Change to X-Y view
    az = 0;
    el = 90;
    view(az,el)
    print([plotdir figtitle '_XY_tf' tf_s '_r' r0_s],'-dpdf','-r300')
    
    % Change to X-Z view
    az = 0;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_XZ_tf' tf_s '_r' r0_s],'-dpdf','-r300')
    
    % Change to Y-Z view
    az = 90;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_YZ_tf' tf_s '_r' r0_s],'-dpdf','-r300')
    
    % Change to X-Z view, 20 degree elevation
    az = 0;
    el = 45;
    view(az,el)
    print([plotdir figtitle '_XZ45_tf' tf_s '_r' r0_s],'-dpdf','-r300')
    
end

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