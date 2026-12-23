%% Script for generating GTG geodesic coordinate grid
%
% Author: Robin T. Bye
%
% Revision date: 12 October 2016
%
% This script requires the following to reside in the same directory:
%
% * gtg_hms2017polar.slx   -- Simulink model
%
% The following parameters in the Simulink model must be set in this script
% before running the model:
%
% * TFinal            -- Simulation time
% * T                 -- Sampling time of ZOH blocks
% * ts                -- Sampling time of simout
% * v_x0              -- Initial value of Integrator1 block
% * v_y0              -- Initial value of Integrator2 block
% * x0                -- Initial value of Integrator3 block
% * y0                -- Initial value of Integrator4 block

%% Init commands
close all, clear all, clc

%% Simulation time and sampling time of ZOH blocks
T      = 0.05;        % ZOH sampling time 50 ms
TFinal = 5;          % Default simulation time
ts     = 0.001;       % Sampling time for simout data
tspan  = 0:ts:TFinal; % Output data points at every T sample

%% Set initial conditions in xy-plane
r0     = 1.0;    % Distance from the origin
theta0 = pi / 2; % 90 degrees from horizontal axis (anticlockwise)

%% Scale factor when setting velocities
M = 1; % magnitude

%% Storage for simulation data
VRZOH     = [];
VTHETAZOH = [];
RZOH      = [];
THETAZOH  = [];
VR        = [];
VTHETA    = [];
R         = [];
THETA     = [];
FR        = [];
FTHETA    = [];

%% Simulation

% Initial angles for trajectories
inc    = 10;          % Increment in degrees
final  = 359;         % Last angle
angles = 0:inc:final; % Initial angles

% Simulate
for i = 1:length(angles)
    
    % Set initial velocities
    theta_i   = angles(i)
    v_r0      =  M * sin(theta_i * 2 * pi / 360);
    v_theta0  = -M * cos(theta_i * 2 * pi / 360);
    
    % Run a single simulation
    sim('gtg_hms2017polarCTS',tspan)
    
    % Store simulation data
    v_rszoh     = simout.Data(:,1);
    v_thetaszoh = simout.Data(:,2);
    rszoh       = simout.Data(:,3);
    thetaszoh   = simout.Data(:,4);
    frs         = simout.Data(:,5);
    fthetas     = simout.Data(:,6);
    v_rs        = simout1.Data(:,1);
    v_thetas    = simout1.Data(:,2);
    rs          = simout1.Data(:,3);
    thetas      = simout1.Data(:,4);
    VRZOH       = [VRZOH, v_rszoh];
    VTHETAZOH   = [VTHETAZOH, v_thetaszoh];
    RZOH        = [RZOH, rszoh];
    THETAZOH    = [THETAZOH, thetaszoh];
    VR          = [VR, v_rs];
    VTHETA      = [VTHETA, v_thetas];
    R           = [R, rs];
    THETA       = [THETA, thetas];
    FR          = [FR, frs];
    FTHETA      = [FTHETA, fthetas];
    
end

%% Plot: Position trajectories in xy-plane

% Close all open figures
close all

% Common title for plots
titlestring = '$y$ vs $x$ for $\theta(0) = 0,10, \ldots ,350^{\circ}$';

% Set box size for figures
sqs = [2,5,10,20];

for i=1:length(sqs)
    
    % Set box size for figures
    sq = sqs(i);
    
    % Continuous trajectories
    figure, hold on
    [rows,cols] = size(R);
    for i=1:cols
        X = R(:,i) .* cos(THETA(:,i));
        Y = R(:,i) .* sin(THETA(:,i));
        plot(X,Y,'-k')
    end
    
    % Circled plots
    [rows,cols] = size(RZOH);
    for i=1:cols
        XZOH = RZOH(1:2:end,i) .* cos(THETAZOH(1:2:end,i));
        YZOH = RZOH(1:2:end,i) .* sin(THETAZOH(1:2:end,i));
        plot(XZOH,YZOH,'o','MarkerSize',2, ...
            'MarkerEdgeColor','none', 'MarkerFaceColor','k')
    end
    
    % Plot settings
    title(titlestring,'Interpreter','latex')
    xlabel('$x$','Interpreter','latex')
    ylabel('$y$','Interpreter','latex')
    xticks((-sq:sq))
    yticks((-sq:sq))
    axis([-sq sq -sq sq])
    axis equal
    ax = gca;
    ax.XTickMode = 'manual';
    ax.YTickMode = 'manual';
    ax.ZTickMode = 'manual';
    ax.XLimMode = 'manual';
    ax.YLimMode = 'manual';
    ax.ZLimMode = 'manual';
    grid minor
    
    % Print figure to pdf
    fig = gcf;
    fig.PaperUnits = 'centimeters';
    fig.PaperPosition = [0 0 20 20];
    print(['Polar_box', num2str(sq)],'-dpdf','-r600')
    
end

%% Plot: Initial velocities vs initial angle

% Close all open figures
% close all

% Sample to investigate
k = 5000;

% Common title for plots
titlestring = '$v_y(0)$ and $v_x(0)$ for $\theta(0) = 0,10, \ldots ,350^{\circ}$';

% Initial velocities for initial angles
figure, hold on
[rows,cols] = size(VR);
for i=1:cols
    v_x = VR(k,i) * cos(THETA(k,i)) - ...
          VTHETA(k,i) * sin(THETA(k,i));
    v_y = VR(k,i) * sin(THETA(k,i)) + ...
          VTHETA(k,i) * cos(THETA(k,i));
    plot((i-1)*10,v_x,'xk')
    plot((i-1)*10,v_y,'ok')
end

% Plot settings
title(titlestring,'Interpreter','latex')
xlabel('$\theta(0)$','Interpreter','latex')
ylabel('$v_x(0)$ and $v_y(0)$','Interpreter','latex')
legend({'$v_x(0)$','$v_y(0)$'},'Interpreter','latex','Location','southwest')

% Print figure to pdf
fig = gcf;
fig.PaperUnits = 'centimeters';
fig.PaperPosition = [0 0 20 20];
print(['PolarVelocity_' num2str(k)],'-dpdf','-r600')

%% Export Simulink model to jpg
print -sgtg_hms2017polarCTS -dpdf -r1200 gtg_hms2017polarCTS