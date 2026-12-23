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
T = 0.05;              % Sampling time 50 ms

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

%% Set initial conditions in theta-plane
% For path along theta2 axis, 
% initial theta1dot must be zero and theta1dot nonzero
x0 = 0.0
y0 = 0.33
theta1dot_init = 0
theta1dot_init_deg = theta1dot_init * 180 / pi % angular velocity degrees
theta2dot_init = 0.5
theta2dot_init_deg = theta2dot_init * 180 / pi % angular velocity degrees

%% xy2theta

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
thd1_0 = [theta1dot_init, theta1dot_init];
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
x03D = x0 + 0.21;
y03D = y0;
z03D = -0.18;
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
% phiG0 = asin(z03D / sqrt(x03D^2 + y03D^2 + z03D^2))
phiG0 = atan2(z03D, sqrt(x03D^2+y03D^2)) 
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
    sim('gtg_hms2015',TFinal)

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
    plot(theta1s,theta2s,'b','LineWidth',2);
    subplot(2,2,2)
    plot(xs,ys,'b','LineWidth',2);
    
    % 3D plot of origin shifted to egocentre
    xs3D = xs + 0.21;
    ys3D = ys;
    zs3D = -0.18*ones(size(xs3D));
    subplot(2,2,3)
    plot3(xs3D,ys3D,zs3D,'b','LineWidth',2);
    
     % Gaze vectors
    rbars3D = sqrt(xs3D.^2 + ys3D.^2 + zs3D.^2);
%     phis3D = asin(zs3D ./ sqrt(xs3D.^2 + ys3D.^2 + zs3D.^2));
    phis3D = atan2(zs3D, sqrt(xs3D.^2+ys3D.^2)) 
    thetas3D = atan2(ys3D,xs3D);
    rbars3Dln = log(rbars3D);
    subplot(2,2,4)
    plot3(thetas3D,phis3D,rbars3Dln,'b','LineWidth',2);
    
end

%% Simulations for alpha (horizontal) grid lines at every point along beta
% SimOut block is set to Ts = 0.01 s
% Samples at 100 ms intervals are required
K = 10;
k1 = 1:K:ceil(length(X)/2)-1;
k2 = ceil(length(X)/2):K:length(X);
kk = [k1 k2];
intk = 0;
for j=1:length(kk)
    k = kk(j)
        
    %% Get theta and xy at point k along beta from Simulink
    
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
    
    %% Set x, y, xdot, ydot at kth point on beta
    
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
        
    %% Add a circle on beta where alpha (horizontal) grid line intersect
    subplot(2,2,1)
    plot(theta1A_sim,theta2A_sim,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','b',...
    'MarkerFaceColor','b',...
    'MarkerSize',1)  
    switch k
        case k2(1)
%            text(theta1A_sim,theta2A_sim+0.05,'$\mathbf{\beta_B}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
        case k2(end)
%            text(theta1A_sim,theta2A_sim-0.05,'$\mathbf{\beta_A}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
    end

    subplot(2,2,2)
    plot(xA,yA,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','b',...
    'MarkerFaceColor','b',...
    'MarkerSize',1)    
    switch k
        case k2(1)
%            text(xA,yA-0.05,'$\mathbf{\beta_B}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
        case k2(end)
%            text(xA,yA+0.05,'$\mathbf{\beta_A}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
    end   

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
    xA3D = xA + 0.21;
    yA3D = yA; 
    zA3D = -0.18;
    subplot(2,2,3)
    plot3(xA3D,yA3D,zA3D,'o',...
    'LineWidth',1,...
    'MarkerEdgeColor','b',...
    'MarkerFaceColor','b',...
    'MarkerSize',1)    
    switch k
        case k2(1)
%            text(xA3D,yA3D,zA3D,'$\mathbf{\beta_B}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
        case k2(end)
%            text(xA3D,yA3D,zA3D,'$\mathbf{\beta_A}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
    end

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
    'MarkerEdgeColor','b',...
    'MarkerFaceColor','b',...
    'MarkerSize',1)    
    switch k
        case k2(1)
%            text(thetaA3D,phiA3D,rbarA3Dln-0.05,'$\mathbf{\beta_B}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
        case k2(end)
%            text(thetaA3D,phiA3D,rbarA3Dln+0.05,'$\mathbf{\beta_A}$',...
%                'HorizontalAlignment','right',...
%                'Interpreter','latex')
    end
    
    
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

% pause
    
    %% Beta simulations
    for i=1:length(thd1B)
        
        % Initial angular velocities
        theta1dot_init = thd1B(i);
        theta2dot_init = thd2B(i);
        
        % Simulation time
        TFinal = TF(i);
        
        % Run simulation
%         sim('gtg',TFinal)
        sim('gtg_hms2015',TFinal)
        
        % Plot xy trajectories of beta emanating from alpha(k) 
        theta1ss = simout.Data(:,3);
        theta2ss = simout.Data(:,4);
        xss = simout.Data(:,5);
        yss = simout.Data(:,6);
        subplot(2,2,1)
        if intk == 0
            % do not plot
        elseif intk == 4
            plot(theta1ss,theta2ss,'r','LineWidth',1.5);
        else
            plot(theta1ss,theta2ss,'k');
        end
                
        subplot(2,2,2)
        if intk == 0
            % do not plot
        elseif intk == 4
            plot(xss,yss,'r','LineWidth',1.5);
        else
            plot(xss,yss,'k');
        end
        
        % 3D plot of origin shifted to egocentre
        xss3D = xss + 0.21;
        yss3D = yss;
        zss3D = -0.18*ones(size(xss3D));
        subplot(2,2,3)
        if intk == 0
            % do not plot
        elseif intk == 4
            plot3(xss3D,yss3D,zss3D,'r','LineWidth',1.5);
        else
            plot3(xss3D,yss3D,zss3D,'k');
        end
        
        % Gaze vectors
        rbarss3D = sqrt(xss3D.^2 + yss3D.^2 + zss3D.^2);
%         phiss3D = asin(zss3D ./ sqrt(xss3D.^2 + yss3D.^2 + zss3D.^2));
        phiss3D = atan2(zss3D, sqrt(xss3D.^2+yss3D.^2))  
        thetass3D = atan2(yss3D,xss3D);
        rbarss3Dln = log(rbarss3D);
        subplot(2,2,4)
        if intk == 0
            % do not plot
        elseif intk == 4
            plot3(thetass3D,phiss3D,rbarss3Dln,'r','LineWidth',1.5);
        else
            plot3(thetass3D,phiss3D,rbarss3Dln,'k');
        end
          
    end
    
    %% Increment intk 
    intk = intk + 1;
end

%% Set figure properties such as labels, title, axes intervals, grid
% figure(fig_all)
% subplot(2,2,4)
% xlabel('X')
% ylabel('Y')
% title('XY coordinates')
% axis([-0.33,0.33,-0.03,0.63])
% grid
% 
% subplot(2,2,3)
% %xlabel('\theta_1')
% %xlabel('\theta_2')
% title('Angular coordinates')
% axis([-1,1.5,0.85,2.9])
% grid

% set(0, 'DefaultFigureVisible', 'on');