%% Script for generating GTG geodesic coordinate grid
%
% Author: Robin T. Bye
%
% HMS 2019
%
% Revision date: 27 September 2019
%
% This script requires the following to reside in the same directory:
%
% * gtg_HMS2015.slx -- Simulink model
% * xy2theta.m      -- Matlab function
% * theta2xy.m      -- Matlab function 
%
% The following parameters in the Simulink model must be set before running
% the model:
%
% * TFinal            -- Simulation time
% * T                 -- Sampling time of ZOH blocks
% * theta1dot_init    -- Initial value of integrator block
% * theta2dot_init    -- Initial value of integrator block
% * theta1_init       -- Initial value of integrator block
% * theta2_init       -- Initial value of integrator block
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
% Uncomment if running this script as standalone
% close all
% clear all
% clc
% figure
% set(0, 'DefaultFigureVisible', 'off');

%% Simulation time and sampling time of ZOH blocks
TFinal_default = 1;  % Default simulation time
T = 0.05;              % Sampling time of 50 ms

%% Parameters for 2D arm model used by Biess et al. (2011)
run("parameters.m")

%% xy2theta
run("parameters_theta1.m")
% Set xdot0 and ydot0 to dummy values of zero since required by xy2theta
xdot0 = 0;
ydot0 = 0;

% Calculate initial theta and thetadot from  x0, y0, x0dot, y0dot
xy0 = [x0; y0; xdot0; ydot0];
theta0 = xy2theta(l1,l2,xy0);

% Set initial conditions in Simulink model
theta1_init = theta0(1)
theta2_init = theta0(2)

% Will use theta1dot and theta2dot set manually above
theta0(3) = theta1dot_init
theta0(4) = theta2dot_init

%% theta2xy

% Calculate x, y, xdot, ydot from theta1, theta2, theta1dot, theta2dot
xy0_check = theta2xy(l1,l2,theta0);
x0_check = xy0_check(1)
y0_check = xy0_check(2)
xdot0_check = xy0_check(3)
ydot0_check = xy0_check(4)

%% Magnitude and direction of tangent to alpha (not needed for simulation)

% Magnitude
mag_alpha0 = sqrt(theta1dot_init^2 + theta2dot_init^2)

% Angle
phi_alpha0 = atan(theta2dot_init / theta1dot_init)
phi_alpha0_deg = phi_alpha0 * 180 / pi

%% Set initial angular velocities for simulations

% Each pair thd1(i) & thd2(i) creates a path emanating from (x0, y0)
thd1_0 = [theta1dot_init, -theta1dot_init];
thd2_0 = [theta2dot_init,  theta2dot_init]; 

%% Set simulation times

% Set all simulation times to default TFinal
TF = TFinal_default * ones(1,length(thd1_0));

% Manually finetune some simulation times for desired length of paths
% TF(1) = 1.26;
% TF(2) = 1.65;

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

%% Create figure to superimpose simulation plots
%
% Create figure for superimposing all plots on same figure
% Fig. 6c and 6d in HMS2015

% Begin with a black bold 'o' for the initial position (x0,y0)
subplot(2,2,1)
plot(theta1_init,theta2_init,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerFaceColor','k',...
    'MarkerSize',4)
hold on;

subplot(2,2,2)
plot(x0,y0,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerFaceColor','k',...
    'MarkerSize',4)
hold on;

%% 3D plot of origin shifted to egocentre
x03D = x0 + 21; % 0.21;
y03D = y0;
z03D = -18; %-0.18;
subplot(2,2,3)
plot3(x03D,y03D,z03D,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerFaceColor','k',...
    'MarkerSize',4)
hold on;

%% Gaze vectors

% Spherical coordinates
rbar0 = sqrt(x03D^2 + y03D^2 + z03D^2)

% phiG0 = asin(sqrt(x03D^2+y03D^2) / sqrt(x03D^2+y03D^2+z03D^2))
phiG0 = atan2(z03D, sqrt(x03D^2+y03D^2)) 
% https://keisan.casio.com/exec/system/1359533867

thetaG0 = atan2(y03D,x03D) % four-quadrant inverse tangent

% Check that we get back position of hand relative to egocentre (origin)
xG = rbar0 * cos(phiG0) * cos(thetaG0) 
yG = rbar0 * cos(phiG0) * sin(thetaG0) 
zG = rbar0 * sin(phiG0)

rbar0ln = log(rbar0)
subplot(2,2,4)
plot3(thetaG0,phiG0,rbar0ln,'o',...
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
%     sim('gtg',TFinal)
    sim('gtg_hms2015_cm',TFinal)
    
    % Get data from workspace
    theta1dots = simout.Data(:,1);
    theta2dots = simout.Data(:,2);
    theta1s = simout.Data(:,3);
    theta2s = simout.Data(:,4);
    xs = simout.Data(:,5);
    ys = simout.Data(:,6);
    
    % Store data for subsequent simulations
    THETA1DOT = [THETA1DOT; theta1dots]; 
    THETA2DOT = [THETA2DOT; theta2dots];
    THETA1 = [THETA1; theta1s];
    THETA2 = [THETA2; theta2s];
    X = [X; xs];
    Y = [Y; ys];
    
    % Fig. 6c and 6d in HMS2015
    subplot(2,2,1)
    plot(theta1s,theta2s,'k','LineWidth',1);
    subplot(2,2,2)
    plot(xs,ys,'k','LineWidth',1);
    
    % 3D plot of origin shifted to egocentre
    xs3D = xs + 21; %0.21;
    ys3D = ys;
    zs3D = -18*ones(size(xs3D));
    subplot(2,2,3)
    plot3(xs3D,ys3D,zs3D,'k','LineWidth',1);
    
    % Gaze vectors
    rbars3D = sqrt(xs3D.^2 + ys3D.^2 + zs3D.^2);
%     phis3D = asin(zs3D ./ sqrt(xs3D.^2 + ys3D.^2 + zs3D.^2));
    phis3D = atan2(zs3D, sqrt(xs3D.^2+ys3D.^2)) 
    thetas3D = atan2(ys3D,xs3D);
    rbars3Dln = log(rbars3D);
    subplot(2,2,4)
    plot3(thetas3D,phis3D,rbars3Dln,'k','LineWidth',1);
    
end

%% Simulations for beta (vertical) grid lines at every point along alpha
% SimOut block is set to Ts = 0.01 s
% Samples at 100 ms intervals are required
K = 10;
k1 = 1:K:ceil(length(X)/2)-1;
k2 = ceil(length(X)/2):K:length(X);
kk = [k1 k2];
for j=1:length(kk)
    k = kk(j)
        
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
    
    %% Set x, y, xdot, ydot at kth point on alpha
    
    % xyA should equal xyA_sim but derivatives in Simulink diverge,
    % (position values are ok) as derivatives 
    % xyA_sim(3:4) deviate slightly from calculated xyA(3:4) 
    % This is because a derivative block requires past values and will both
    % lag and be slightly inaccurate from the true derivatives
    % Should therefore use theta2xy to find derivatives!
    xyA = theta2xy(l1,l2,thetaA_sim)
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Extract from calculation above
    xA = xyA(1)
    yA = xyA(2)
    xdotA = xyA(3)
    ydotA = xyA(4)
        
    %% Add a circle on alpha where beta (vertical) grid line intersect
    subplot(2,2,1)
    plot(theta1A_sim,theta2A_sim,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerSize',4)    
    subplot(2,2,2)
    plot(xA,yA,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerSize',4)
    
    %% 3D plot of hand with origin shifted to egocentre
    % First we need to replot the (oldx,oldy) data in figure 6d in a new 
    % 3D Euclidean space (x,y,z) with the origin shifted from its position 
    % in figure 6d to its new position at the egocentre. 
    % I think this involves adding .21m to the oldx data, 
    % not changing the oldy data, 
    % and locating the horizontal plane in which the hand moves at -.18m 
    % on the new z-axis. 
    % (Think about looking at the position of your own hand as you move it 
    % in the horizontal plane at shoulder height.)
    xA3D = xA + 21;%0.21;
    yA3D = yA; 
    zA3D = -18; %-0.18;
    subplot(2,2,3)
    plot3(xA3D,yA3D,zA3D,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerSize',4)    
    
    %% Gaze vectors
    % Spherical coordinates
    rbarA3D = sqrt(xA3D^2 + yA3D^2 + zA3D^2)
%     phiA3D = asin(zA3D / sqrt(xA3D^2 + yA3D^2 + zA3D^2))
    phiA3D = atan2(zA3D, sqrt(xA3D^2+yA3D^2)) 
    thetaA3D = atan2(yA3D,xA3D) % four-quadrant inverse tangent
    rbarA3Dln = log(rbarA3D)
    subplot(2,2,4)
    plot3(thetaA3D,phiA3D,rbarA3Dln,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','k',...
    'MarkerSize',4)    
    
    %% Set initial angles for beta paths
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Set Simulink parameters
    theta1_init = theta1A_sim
    theta2_init = theta2A_sim
    
    %% Set initial angular velocities for beta paths
    
    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
        
    % Set initial beta theta velocities orthogonal to alpha theta velocities
    theta1dotB = -theta2dotA_sim;
    theta2dotB = theta1dotA_sim;
    thetadotB = [theta1dotB; theta2dotB];
 
    % Set Simulink parameters
    theta1dot_init = thetadotB(1)
    theta2dot_init = thetadotB(2)
    
    %% Magnitude and direction of tangent to alpha and beta (not needed)

    % Debug message
    disp(strcat('Iteration k=', num2str(k)))
    
    % Magnitude    
    mag_alpha = sqrt(theta1dotA_sim^2 + theta2dotA_sim^2)
    mag_beta = sqrt(theta1dotB^2 + theta2dotB^2)
    
    % Angle
    phi_alpha = atan(theta2dotA_sim / theta1dotA_sim)
    phi_beta = atan(theta2dotB / theta1dotB)
    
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
%         sim('gtg',TFinal)
        sim('gtg_hms2015_cm',TFinal)
        
        % Plot xy trajectories of beta emanating from alpha(k) 
        theta1ss = simout.Data(:,3);
        theta2ss = simout.Data(:,4);        
        xss = simout.Data(:,5);
        yss = simout.Data(:,6);
        subplot(2,2,1)
        plot(theta1ss,theta2ss,'k');
        subplot(2,2,2)
        plot(xss,yss,'k');
        
        % 3D plot of origin shifted to egocentre
        xss3D = xss + 21; %0.21;
        yss3D = yss;
        zss3D = -18*ones(size(xss3D));
        subplot(2,2,3)
        plot3(xss3D,yss3D,zss3D,'k');
        
        % Gaze vectors
        rbarss3D = sqrt(xss3D.^2 + yss3D.^2 + zss3D.^2);
%         phiss3D = asin(zss3D ./ sqrt(xss3D.^2 + yss3D.^2 + zss3D.^2));
        phiss3D = atan2(zss3D, sqrt(xss3D.^2+yss3D.^2)) 
        thetass3D = atan2(yss3D,xss3D);
        rbarss3Dln = log(rbarss3D);
        subplot(2,2,4)
        plot3(thetass3D,phiss3D,rbarss3Dln,'k');
         
    end
end

%% Set figure properties such as labels, title, axes intervals, grid
% figure(fig_all)
% subplot(2,2,4)
% xlabel('X')
% ylabel('Y')
% title('XY coordinates')
% axis([-0.33,0.33,-0.03,0.63])
% grid

% subplot(2,2,3)
%xlabel('\theta_1')
%xlabel('\theta_2')
% title('Angular coordinates')
% axis([-1,1.5,0.85,2.9])
% grid

% set(0, 'DefaultFigureVisible', 'on');