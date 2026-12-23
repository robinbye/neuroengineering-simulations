function fig = plotsingle(gtgdata,varargin)

%% Function for plotting a single plot of 3D GTG geodesics
%
% Author: Robin T. Bye
% Last updated: 24 April 2018


%% Variable plotting parameters

if nargin == 0
    
    % Set scenario
    caseB = 'B1';
    
    % Set axesdim
    % axesdim = [caseB '-FPV'];
    axesdim = [caseB '-3D'];
    % axesdim = [caseB '-3D-zoom'];
    
    % Set perspective
    perspective = 'XY';
    
    % r0
    r0 = 1.0;
    
    % time interval between dots dk in multiples of 0.05 sec
    dk = 4; % 200 ms
    
else
    caseB = varargin{1};
    axesdim = [caseB '-' varargin{2}];
    perspective = varargin{3};
    r0 = varargin{4};
    dk = varargin{5};
end

%% Access data
X      = gtgdata{1};
Y      = gtgdata{2};
Z      = gtgdata{3};
% VX0    = gtgdata{4};
% VY0    = gtgdata{5};
% VZ0    = gtgdata{6};
% R      = gtgdata{7};
% THETA  = gtgdata{8};
% PHI    = gtgdata{9};
% VR     = gtgdata{10};
% VTHETA = gtgdata{11};
% VPHI   = gtgdata{12};


%% Create 3D figure and print it

% Plot all trajectories with linewidth = 1
fig3D = figure;
[rows,cols] = size(X);
for i=1:cols
    plot3(X(:,i),Y(:,i),Z(:,i),'k','LineWidth',0.5)
    hold on
    plot3(X(1:dk:end,i),Y(1:dk:end,i),Z(1:dk:end,i),'o','MarkerSize',1.5, ...
        'MarkerEdgeColor','none', 'MarkerFaceColor','k')
end

% Plot trajectories in 0, 90, 180, 270 deg directions with linewidth = 1.5
plot3(X(:,1),Y(:,1),Z(:,1),'k','LineWidth',1)
plot3(X(:,10),Y(:,10),Z(:,10),'k','LineWidth',1)
plot3(X(:,19),Y(:,19),Z(:,19),'k','LineWidth',1)
plot3(X(:,28),Y(:,28),Z(:,28),'k','LineWidth',1)
plot3(X(1:dk:end,1),Y(1:dk:end,1),Z(1:dk:end,1),'o','MarkerSize',1.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')
plot3(X(1:dk:end,10),Y(1:dk:end,10),Z(1:dk:end,10),'o','MarkerSize',1.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')
plot3(X(1:dk:end,19),Y(1:dk:end,19),Z(1:dk:end,19),'o','MarkerSize',1.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')
plot3(X(1:dk:end,28),Y(1:dk:end,28),Z(1:dk:end,28),'o','MarkerSize',1.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')

% Add labels and heading
% title('Title','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')

% Set box size for figures
switch axesdim
    % First-person view
    case 'B1-FPV'
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((0:sq))
        axis([-sq sq 0 sq 0 sq])
        pbaspect([2 1 1])
        
    % 3D view
    case 'B1-3D'
        sq = 10;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq sq -sq sq -sq sq])
        pbaspect([1 1 1])
        
    % 3D view zoomed in
    case 'B1-3D-zoom'
        sq = 2;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq sq r0-sq r0+sq -sq sq])
        pbaspect([1 1 1])
        
    % First-person view, top quadrant (z>0)
    case 'B2-FPV'
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((0:sq))
        axis([-sq sq 0 sq 0 sq])
        pbaspect([2 1 1])
        
    % First person view (including negative z)
    case 'B2-FPV2'
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((-sq:sq))
        axis([-sq sq 0 sq -sq sq])
        pbaspect([2 1 2])
        
    % 3D view
    case 'B2-3D'
        sq = r0;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq sq -sq sq -sq sq])
        pbaspect([1 1 1])    
    
        
    % 3D view
    case 'B2-3DC'
        xticks((-10:2:10))
        yticks((-10:2:6))
        zticks((-8:2:10))
        axis([-10 10 -10 6 -10 10])
        pbaspect([18 16 20])
        
    % First-person view, top quadrant (z>0)
    case 'B2-FPVC'
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((0:2:10))
        axis([-8 8 0 6 0 10])
        pbaspect([16 6 10])
        
    % First person view (including negative z)
    case 'B2-FPV2C'
        sq = 2*r0;
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((-6:2:10))
        axis([-8 8 0 6 -6 10])
        pbaspect([16 6 16])
        
    otherwise
        sq = r0;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq-0.1 sq+0.1 -sq-0.1 sq+0.1 -sq-0.1 sq+0.1])
        pbaspect([1 1 1])
        
end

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
% print([plotdir figtitle],'-dpdf','-r300')

%% Perspective

switch perspective
    
    % Keep default 3D format
    case '3D'
        % do nothing
        
    % Change to X-Y view
    case 'XY'
        az = 0;
        el = 90;
        view(az,el)
        
    % Change to X-Z view
    case 'XZ'
        az = 0;
        el = 0;
        view(az,el)
        
    % Change to Y-Z view
    case 'YZ'
        az = 90;
        el = 0;
        view(az,el)
        
    % Change to X-Z view, 20 degree elevation
    case 'XZ20'
        az = 0;
        el = 20;
        view(az,el)
end

% Print figure in selected perspective
% print([plotdir figtitle '_' perspective],'-dpdf','-r300')


