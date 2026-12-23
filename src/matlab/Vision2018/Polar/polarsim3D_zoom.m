%% Script for generating 3D GTG geodesics using polar coordinates
% Plots for HMS article 
% Author: Robin T. Bye
% Last updated: 23 June 2017
% Simulator scenarios:
% B1: phi_i = 0, theta_i = 0, inc, ..., 180
% B2: theta_i = 0, phi_i = 0, inc, ..., 180
% B3: theta_i = 90, phi_i = 0, inc, ..., 180

close all; clear all;

%% Set directory for plots
plotdir = './plotsJNE/';
% Create directory if it does not exist
if (exist(plotdir) ~= 7), mkdir(plotdir), end

%% Set scenario
caseB = 'B1';

% viewpoint = [caseB '-FPV'];
viewpoint = [caseB '-3D'];
% viewpoint = [caseB '-3D-zoom'];

%% Set initial conditions in xyz-plane

% Initial position in Cartesian coordinates
% x0 = 0.0;
% y0 = 1.0;
% z0 = 0.0;

% Initial position in spherical coordinates
r0     = 1.0;
theta0 = pi/2;
phi0   = 0;

% Scale factor for velocities
M = 1;

% Initial angles to simulate
inc    = 10;          % Increment in degrees
final  = 350;         % Last angle
angles = 0:inc:final; % Initial angles

%% Figure title and filenames

% Common title for plots
titlestringB1 = ...
    ['Initial conditions $\theta(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, $\phi(0) = 0^{\circ}$, r(0)=' num2str(r0)];
titlestringB2 = ...
    ['Initial conditions $\theta(0) = 0^{\circ}$, $\phi(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, r(0)=' num2str(r0)];
titlestringB3 = ...
    ['Initial conditions $\theta(0) = 90^{\circ}$, $\phi(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, r(0)=' num2str(r0)];
titlestringB4 = ...
    ['Initial conditions $\theta(0) = 0^{\circ}$, $\phi(0) = 0^{\circ}$,' num2str(inc) ...
    '$^{\circ},\ldots$,' num2str(final) '$^{\circ}$, r(0)=' num2str(r0)];



% Common prefix for filenames
figtitleB1 = 'PolarScriptSim3D_B1';
figtitleB2 = 'PolarScriptSim3D_B2';
figtitleB3 = 'PolarScriptSim3D_B3';
figtitleB4 = 'PolarScriptSim3D_B4';

%% Simulation times
t0    = 0.0;             % Initial time
ts    = 0.15;            % Sample time
tfs   = [3.4];      % Final time

%% Simulation
for k = 1:length(tfs) % Simulate for various durations tf
    
    % Storage
    R      = [];
    THETA  = [];
    PHI    = [];
    VR     = [];
    VTHETA = [];
    VPHI   = [];
    X      = [];
    Y      = [];
    Z      = [];
    VX0    = [];
    VY0    = [];
    VZ0    = [];
    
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
                theta_i = 0;
                phi_i   = angles(i) * 2 * pi / 360;
                titlestring = titlestringB4;
                figtitle = figtitleB4;    
            otherwise
                theta_i = angles(i) * 2 * pi / 360;
                phi_i   = 0;
                titlestring = titlestringB1;
                figtitle = figtitleB1;
        end
              
        % Set initial velocities
        v_x0  = M * cos(phi_i) * cos(theta_i);
        v_y0  = M * cos(phi_i) * sin(theta_i);
        v_z0  = M * sin(phi_i);
        
        % Store initial velocities
        VX0 = [VX0, v_x0];
        VY0 = [VY0, v_y0];
        VZ0 = [VZ0, v_z0];
        
        % Initial velocities
        v_r0     = v_y0;
        v_theta0 = -v_x0;
        v_phi0   = v_z0;
        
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
        [tout, xout] = ode23s(@polarsys, tspan, x0, opts);
        
        % Time response polar
        rs       = xout(:,1);
        thetas   = xout(:,2);
        phis     = xout(:,3);
        v_rs     = xout(:,4);
        v_thetas = xout(:,5);
        v_phis   = xout(:,6);
        
        % Time response Euclidean
        xs = rs .* cos(thetas) .* cos(phis);
        ys = rs .* sin(thetas) .* cos(phis);
        zs = rs .* sin(phis);
        
        % Save data
        R      = [R, rs];
        THETA  = [THETA, thetas];
        PHI    = [PHI, phis];
        VR     = [VR, v_rs];
        VTHETA = [VTHETA, v_thetas];
        VPHI   = [VPHI, v_phis];
        X      = [X, xs];
        Y      = [Y, ys];
        Z      = [Z, zs];
        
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
        plot3(X(:,i),Y(:,i),Z(:,i),'o','MarkerSize',1.5, ...
            'MarkerEdgeColor','none', 'MarkerFaceColor','k')
    end
    plot3(X(:,1),Y(:,1),Z(:,1),'k','LineWidth',1.5)
    plot3(X(:,19),Y(:,19),Z(:,19),'k','LineWidth',1.5)
    plot3(X(:,1),Y(:,1),Z(:,1),'o','MarkerSize',2.5, ...
            'MarkerEdgeColor','none', 'MarkerFaceColor','k')
    plot3(X(:,19),Y(:,19),Z(:,19),'o','MarkerSize',2.5, ...
            'MarkerEdgeColor','none', 'MarkerFaceColor','k')
    grid on
    
    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')
    
    % Set box size for figures
    switch viewpoint
        case 'B1-FPV'
            sq = r0;
            xticks((-sq:sq))
            yticks((0:sq))
            zticks((0:sq))
            axis([-sq sq 0 sq+0.1 0 sq])
    
        case 'B1-3D'
            sq = 10;
            xticks((-sq:sq))
            yticks((-sq:sq))
            zticks((-sq:sq))
            axis([-sq sq -sq sq -sq sq])
            pbaspect([1 1 1])
            
        case 'B1-3D-zoom'
            sq = 2;
            xticks((-sq:sq))
            yticks((-sq:sq))
            zticks((-sq:sq))
            axis([-sq sq r0-sq r0+sq -sq sq])
            pbaspect([1 1 1])

        case 'B2-FPV'
            sq = r0;
            xticks((-sq:sq))
            yticks((0:sq))
            zticks((0:sq))
            axis([-sq sq 0 sq+0.1 0 sq])
    
        case 'B2-3D'
            sq = r0;
            xticks((-sq:sq))
            yticks((-sq:sq))
            zticks((-sq:sq))
            axis([-sq-0.1 sq+0.1 -sq-0.1 sq+0.1 -sq-0.1 sq+0.1])

        otherwise 
            sq = r0;
            xticks((-sq:sq))
            yticks((-sq:sq))
            zticks((-sq:sq))
            axis([-sq-0.1 sq+0.1 -sq-0.1 sq+0.1 -sq-0.1 sq+0.1])

    end
    
    %     axis equal
    ax = gca;
    ax.XTickMode = 'manual';
    ax.YTickMode = 'manual';
    ax.ZTickMode = 'manual';
    ax.XLimMode = 'manual';
    ax.YLimMode = 'manual';
    ax.ZLimMode = 'manual';
    grid minor
    
    % Print plot to pdf
    fig = gcf;
    fig.PaperUnits = 'centimeters';
    fig.PaperPosition = [0 0 20 20];
    tf_s = num2str(tf);
    tf_s(tf_s == '.') = '_';
    print([plotdir figtitle '_3D_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
      
    % Save figure as Matlab fig file
    saveas(gcf, [plotdir figtitle '_3D_tf' tf_s '_r' num2str(r0)], 'fig')
    
    % Change to X-Y view
    az = 0;
    el = 90;
    view(az,el)
    print([plotdir figtitle '_XY_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to X-Z view
    az = 0;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_XZ_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to Y-Z view
    az = 90;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_YZ_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to X-Z view, 20 degree elevation
    az = 0;
    el = 20;
    view(az,el)
    print([plotdir figtitle '_XZ20_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    %% With initial conditions
    
    % Set to default 3D view (az = -37.5, el = 30)
    view(3)
    
    % 3D quiver plot    
    q3d = quiver3(gca,X(1,:),Y(1,:),Z(1,:),VX0,VY0,VZ0, ...
        'Color','k', ...
        'AutoScale','off', ...
        'LineWidth',1);
    q3d = quiver3(gca,X(1,1),Y(1,1),Z(1,1),VX0(1),VY0(1),VZ0(1), ...
        'Color','k', ...
        'AutoScale','off', ...
        'LineWidth',2);
    q3d = quiver3(gca,X(1,19),Y(1,19),Z(1,19),VX0(19),VY0(19),VZ0(19), ...
        'Color','k', ...
        'AutoScale','off', ...
        'LineWidth',2);

%     axis([-r0 r0 0 r0+r0 -r0 r0])
    print([plotdir figtitle '_3D_init_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to X-Y view
    az = 0;
    el = 90;
    view(az,el)
    print([plotdir figtitle '_XY_init_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to X-Z view
    az = 0;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_XZ_init_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    % Change to Y-Z view
    az = 90;
    el = 0;
    view(az,el)
    print([plotdir figtitle '_YZ_init_tf' tf_s '_r' num2str(r0)],'-dpdf','-r300')
    
    
    %% With initial conditions

    % XY plane
    fig_initXY = figure
    qxy = quiver(X(1,:),Y(1,:),VX0,VY0, ...
        'Color','b', ...
        'AutoScale','off');
    grid on
    
    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')
    
    % XZ plane
    fig_initXZ = figure
    qxz = quiver(X(1,:),Z(1,:),VX0,VZ0, ...
        'Color','b', ...
        'AutoScale','off');
    grid on

    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')

    % XZ plane
    fig_initYZ = figure
    qyz = quiver(Y(1,:),Z(1,:),VY0,VZ0, ...
        'Color','k', ...
        'AutoScale','off');
    grid on
    
    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')

    % XYZ 3D
    fig_init3D = figure
    q3d = quiver3(X(1,:),Y(1,:),Z(1,:),VX0,VY0,VZ0, ...
        'Color','k', ...
        'AutoScale','off', ...
        'MaxHeadSize', 0.01);
    grid on
    
    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')

    %% Quiver3 fix
    
    headWidth = 8;
    headLength = 8;
%     LineLength = 0.08;
    
    %get the data from regular quiver
    Uq = q3d.UData;
    Vq = q3d.VData;
    Wq = q3d.WData;
    Xq = q3d.XData;
    Yq = q3d.YData;
    Zq = q3d.ZData;
    
    %right version (with annotation)
    fig_init2D_fix = figure
    hold on
    for ii = 1:length(Xq)
            headWidth = 5;
            ah = annotation('arrow', ...
                'headStyle','cback1', ...
                'HeadLength',headLength, ...
                'HeadWidth',headWidth);
            set(ah,'parent',gca);
            set(ah,'position', [Xq(ii) Zq(ii) Uq(ii) Wq(ii)]);
    end
    axis([-1 1 -1 1])
    grid on

    % Add labels and heading
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    zlabel('$z$','Interpreter','latex')
    
    %% Save 3D interactive plot
    
    % Get figure
    figure(fig)
    
    % Set to default 3D view (az = -37.5, el = 30)
    view(3)
    
    % Set equal axes
    sq = 2*r0;
    xticks((-sq:sq))
    yticks((-sq:sq))
    zticks((-sq:sq))
    axis([-sq sq -sq sq -sq sq])
    
    % Save 3D interactive pdf
    fig2pdf3d(gca, [figtitle '_3D_tf' tf_s '_r' num2str(r0) '_interactive'])
    
end

%% System equations
function dxdt = polarsys(t,x)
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