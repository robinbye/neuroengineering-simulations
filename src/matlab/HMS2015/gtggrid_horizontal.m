%% Script for generating GTG geodesic coordinate grid
%
% Author: Robin T. Bye
%
% Revision date: 7 June 2015
%
% This script requires the following to reside in the same directory:
%
% * gtg.slx     -- Simulink model
% * xy2theta.m  -- Matlab function
% * theta2xy.m  -- Matlab function 
%
% The following parameters in the Simulink model must be set before running
% the model:
%
% * TFinal            -- Simulation time
% * T                 -- Sampling time of ZOH blocks
% * theta1dot_init    -- Initial value of Integrator2 block
% * theta2dot_init    -- Initial value of Integrator block
% * theta1_init       -- Initial value of Integrator3 block
% * theta2_init       -- Initial value of Integrator4 block
%
% Notation:
%
% * theta       = [theta1; theta2; theta1dot; theta2dot]
% * xy          = [x; y; xdot; ydot]
% * varname_sim = value read from Simulink
% * varname0    = initial value 
% * varnameA    = value related to alpha path
% * varnameB    = value related to beta path
%
% Helper functions:
% 
% <include>xy2theta.m</include>
%
% <include>theta2xy.m</include>


%% Init commands
% close all
% clear all
% clc
% set(0, 'DefaultFigureVisible', 'off');

%% Simulation time and sampling time of ZOH blocks
TFinal_default = 1.5;  % Default simulation time
T = 0.05;               % Sampling time ZOH 50 ms

%% Parameters for 2D arm model used by Biess et al. (2011)

% Physical parameters
l1 = 0.30;      % m, length of upper arm
l2 = 0.345;     % m, length of forearm
m1 = 2.52;      % kg, mass of upper arm
m2 = 2.07;      % kg, mass of forearm
a1 = 0.142;     % m, distance to centre of mass of upper arm
a2 = 0.225;     % m, distance to centre of mass of forearm
I1x = 0.019;    % kg m^2, moment of inertia of upper arm
I2x = 0.021;    % kg m^2, moment of inertia of forearm

% Derived auxiliary parameters
I1 = I1x + m1 * a1^2 + m2 * l1^2;
I3 = I2x + m2 * a2^2;
I5 = m2 * l1 * a2;

%% Set initial conditions in xy-plane
% For horizontal path, initial y0dot must be zero and x0dot nonzero
x0 = 0.0
y0 = 0.33
xdot0 = 0
ydot0 = 0.2
xy0 = [x0; y0; xdot0; ydot0];

%% xy2theta

% Calculate initial theta and thetadot from  x0, y0, x0dot, y0dot
theta0 = xy2theta(l1,l2,xy0);

% Set initial conditions in Simulink model
theta1_init = theta0(1)
theta2_init = theta0(2)
theta1dot_init = theta0(3)
theta1dot_init_deg = theta1dot_init * 180 / pi % angular velocity degrees
theta2dot_init = theta0(4)
theta1dot_init_deg = theta1dot_init * 180 / pi % angular velocity degrees

% Auxiliary angles from earlier work, probably not needed for anything
theta3_init = theta0(5); 
theta4_init = theta0(6);

%% theta2xy

% Calculate x, y, xdot, ydot from theta1, theta2, theta1dot, theta2dot
% Should return x0, y0, x0dot, y0dot set above
xy0_check = theta2xy(l1,l2,theta0);
x0_check = xy0_check(1)
y0_check = xy0_check(2)
xdot0_check = xy0_check(3)
ydot0_check = xy0_check(4)

%% Magnitude and direction of tangent to alpha (not needed for simulation)

% Magnitude
mag_alpha0 = sqrt(xdot0^2 + ydot0^2)

% Angle
phi_alpha0 = atan(ydot0 / xdot0)

%% Set initial angular velocities for simulations

% Each pair thd1(i) & thd2(i) creates a path emanating from (x0, y0)
thd1_0 = [theta1dot_init, -theta1dot_init];
thd2_0 = [theta2dot_init, -theta2dot_init]; 

%% Set simulation times

% Set all simulation times to default TFinal
TF = TFinal_default * ones(1,length(thd1_0));

% Manually finetune some simulation times for desired length of paths
% TF(1) = 1.5;
% TF(2) = 1.5;

%% Initial data storage vectors

% Vectors to hold all theta angular velocities along alpha
THETA1DOT = [];
THETA2DOT = [];

% Vectors to hold all theta angles along alpha
THETA1 = [];
THETA2 = [];

% Vectors to hold all x and y positions along alpha
X = [];
Y = [];

% Vectors to hold all x and y derivatives along alpha
XD = [];
YD = [];

%% Create figure to superimpose simulation plots

% Create figure for superimposing all plots on same figure
% fig_all = figure;

% Begin with a black bold plus for the initial position (x0,y0)
subplot(2,2,1)
plot(x0,y0,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerFaceColor','k',...
    'MarkerSize',4)
hold on;

subplot(2,2,2)
plot(theta1_init,theta2_init,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerFaceColor','k',...
    'MarkerSize',4)
hold on;

%% Simulations to generate alpha paths emanating from (x0,y0)

% Loop through all combinations of initial angular velocities
for i=1:length(thd1_0)
        
    % Set initial angular velocities
    theta1dot_init = thd1_0(i);
    theta2dot_init = thd2_0(i);
    
    % Set simulation time
    TFinal = TF(i);
    
    % Run simulation
    sim('gtg',TFinal)

    % Get data from workspace
    theta1dots = simout.Data(:,1);
    theta2dots = simout.Data(:,2);
    theta1s = simout.Data(:,3);
    theta2s = simout.Data(:,4);
    xs = simout.Data(:,5);
    ys = simout.Data(:,6);
    xdots = simout.Data(:,7);
    ydots = simout.Data(:,8);
    
    % Store data for subsequent simulations
    THETA1DOT = [THETA1DOT; theta1dots]; 
    THETA2DOT = [THETA2DOT; theta2dots];
    THETA1 = [THETA1; theta1s];
    THETA2 = [THETA2; theta2s];
    X = [X; xs];
    Y = [Y; ys];
    XD = [XD; xdots];
    YD = [YD; ydots];

    % Plot x and y trajectories on figure
%     figure(fig_all);
    subplot(2,2,1)
    plot(xs,ys,'k','LineWidth',2);
    subplot(2,2,2)
    plot(theta1s,theta2s,'k','LineWidth',2);
        
end

% figure(fig_all);
% axis([-0.33,0.33,-0.03,0.63])

%% Simulations for beta (horizontal) grid lines at every point along alpha

% Create vertical lines at every K sample to avoid cluttered plot
K = 10;
% 11*K is start of second path
k1 = 1:K:151;
k2 = 152:K:302;
kk = [k1 k2];
% for k=1:K:length(X)
for j=1:length(kk)
    k = kk(j)
% for k=1:1
        
    %% Get theta and xy at point k along alpha from Simulink
    
    % Angles and angular velocities at k from Simulink 
    theta1dotA_sim = THETA1DOT(k);
    theta2dotA_sim = THETA2DOT(k);
    theta1A_sim = THETA1(k);
    theta2A_sim = THETA2(k);
    thetaA_sim = ...
        [theta1A_sim; theta2A_sim; theta1dotA_sim; theta2dotA_sim];

    % Positions and velocities at k from Simulink
    xA_sim = X(k);
    yA_sim = Y(k);
    xdotA_sim = XD(k); % Don't use, calculate using theta2xy instead
    ydotA_sim = YD(k); % Don't use, calculate using theta2xy instead
    xyA_sim = [xA_sim; yA_sim; xdotA_sim; ydotA_sim];
    
    %% Test for comparing Simulink values with theta2xy
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
    
    % xyA should equal xyA_sim but derivatives in Simulink diverge, as
    % xyA_sim(3:4) deviate slightly from calculated xyA(3:4) 
    % This is because a derivative block requires past values and will both
    % lag and be slightly inaccurate from the true derivatives
    % Should therefore use theta2xy to find derivatives!
    xyA = theta2xy(l1,l2,thetaA_sim)
    
    % Print out for comparison
    xyA_sim 
    
    %% Set x, y, xdot, ydot at kth point on alpha
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Extract from calculation above
    xA = xyA(1)
    yA = xyA(2)
    xdotA = xyA(3)
    ydotA = xyA(4)
        
    %% Add a circle on alpha where beta (vertical) grid line intersect
%     figure(fig_all)
    subplot(2,2,1)
    plot(xA,yA,'ko')
    subplot(2,2,2)
    plot(theta1A_sim,theta2A_sim,'ko')
    
    %% Set initial angles for beta paths
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Set Simulink parameters
    theta1_init = theta1A_sim
    theta2_init = theta2A_sim
    
    %% Set initial angular velocities for beta paths
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Set initial beta xy velocities orthogonal to alpha xy velocities
    xdotB = -ydotA
    ydotB = xdotA
    
    % Formula F: xydot = A * thetadot to find theta1dot and theta2dot
    A = zeros(2,2);
    A(1,1) = -l1 * sin(theta1_init) - l2 * sin(theta1_init + theta2_init);
    A(1,2) = -l2 * sin(theta1_init  + theta2_init);
    A(2,1) =  l1 * cos(theta1_init) + l2 * cos(theta1_init + theta2_init);
    A(2,2) =  l2 * cos(theta1_init + theta2_init);
    xydotB = [xdotB; ydotB];
    thetadotB = inv(A) * xydotB;
    
    % Set Simulink parameters
    theta1dot_init = thetadotB(1)
    theta2dot_init = thetadotB(2)
    
    %% Magnitude and direction of tangent to alpha and beta (not needed)

    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
    
    % Magnitude    
    mag_alpha = sqrt(xdotA^2 + ydotA^2)
    mag_beta = sqrt(xdotB^2 + ydotB^2)
    
    % Angle
    phi_alpha = atan(ydotA / xdotA)
    phi_beta = atan(ydotB / xdotB)
    
    % Angle difference should be 90 degrees for orthogonality
    deltaPhi_deg = (phi_alpha - phi_beta) * 180 / pi
    
    %% Update combinations of initial velocities 
    thd1B = [theta1dot_init, -theta1dot_init];
    thd2B = [theta2dot_init, -theta2dot_init];
    
    % Set all simulation times to default TFinal
    TF = TFinal_default * ones(1,length(thd1B));
    
    % Manually finetune some simulation times for desired length of paths
%     TF(1) = 1.26;
%     TF(2) = 1.26;
    
    % The last few paths are too long, so manually reduce simulation time
%     if k == length(X) - 2*K
%         TF(1) = 1.15;
%         TF(2) = 1.15;
%     end
%     if k == length(X) - K
%         TF(1) = 1;
%         TF(2) = 1;
%     end
    
    %% Beta simulations
    for i=1:length(thd1B)
        
        % Initial angular velocities
        theta1dot_init = thd1B(i);
        theta2dot_init = thd2B(i);
        
        % Simulation time
        TFinal = TF(i);
        
        % Run simulation
        sim('gtg',TFinal)
        
        % Plot xy trajectories of beta emanating from alpha(k) 
%         figure(fig_all);
        theta1ss = simout.Data(:,3);
        theta2ss = simout.Data(:,4);
        xss = simout.Data(:,5);
        yss = simout.Data(:,6);
        if i == 1
            subplot(2,2,1)
            plot(xss,yss,'k');
            subplot(2,2,2)
            plot(theta1ss,theta2ss,'k');
        else
            subplot(2,2,1)
            plot(xss,yss,'k');
            subplot(2,2,2)
            plot(theta1ss,theta2ss,'k');
        end
         
    end
end

%% Set figure properties such as labels, title, axes intervals, grid
% figure(fig_all)
% subplot(2,2,1)
% xlabel('x')
% ylabel('y')
% title('XY coordinates')
% axis([-0.33,0.33,-0.03,0.63])
% grid

% subplot(2,2,2)
%xlabel('\theta_1')
%xlabel('\theta_2')
% title('Angular coordinates')
% axis([-1,1.5,0.85,2.9])
% grid

% set(0, 'DefaultFigureVisible', 'on');