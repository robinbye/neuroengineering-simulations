%% Script for plotting 3D GTG geodesics
% 
% Author: Robin T. Bye
% Last updated: 23 April 2018

%% Plot configuration

% Set directory for plots
plotdir = './plotsJNE/';
% Create directory if it does not exist
if (exist(plotdir) ~= 7), mkdir(plotdir), end

% Set scenario
caseB = 'B1';

% Set viewpoint
% viewpoint = [caseB '-FPV'];
viewpoint = [caseB '-3D'];
% viewpoint = [caseB '-3D-zoom'];

% Common prefix for filenames
figtitle = ['SphericalSim3D_' caseB];


%% Plots

% Plot all trajectories with linewidth = 1
figure
[rows,cols] = size(X);
for i=1:cols
    plot3(X(:,i),Y(:,i),Z(:,i),'k')
    hold on
    plot3(X(:,i),Y(:,i),Z(:,i),'o','MarkerSize',1.5, ...
        'MarkerEdgeColor','none', 'MarkerFaceColor','k')
end

% Plot trajectories emanating in 0 and 180 deg directions with linewidth = 1.5
plot3(X(:,1),Y(:,1),Z(:,1),'k','LineWidth',1.5)
plot3(X(:,19),Y(:,19),Z(:,19),'k','LineWidth',1.5)
plot3(X(:,1),Y(:,1),Z(:,1),'o','MarkerSize',2.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')
plot3(X(:,19),Y(:,19),Z(:,19),'o','MarkerSize',2.5, ...
    'MarkerEdgeColor','none', 'MarkerFaceColor','k')
grid on

% Add labels and heading
title('Title','Interpreter','latex')
xlabel('$x$','Interpreter','latex')
ylabel('$y$','Interpreter','latex')
zlabel('$z$','Interpreter','latex')

% Set box size for figures
switch viewpoint
    % First-person view
    case 'B1-FPV'
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((0:sq))
        axis([-sq sq 0 sq+0.1 0 sq])
        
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
        
    %     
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
print([plotdir figtitle],'-dpdf','-r300')

% Save figure as Matlab fig file
saveas(gcf, [plotdir figtitle '_3D'], 'fig')

% Change to X-Y view
az = 0;
el = 90;
view(az,el)
print([plotdir figtitle '_XY'],'-dpdf','-r300')

% Change to X-Z view
az = 0;
el = 0;
view(az,el)
print([plotdir figtitle '_XZ'],'-dpdf','-r300')

% Change to Y-Z view
az = 90;
el = 0;
view(az,el)
print([plotdir figtitle '_YZ'],'-dpdf','-r300')

% Change to X-Z view, 20 degree elevation
az = 0;
el = 20;
view(az,el)
print([plotdir figtitle '_XZ20'],'-dpdf','-r300')

%% 3D views with initial conditions of velocities alphadot(0)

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
print([plotdir figtitle '_3D_init'],'-dpdf','-r300')

% Change to X-Y view
az = 0;
el = 90;
view(az,el)
print([plotdir figtitle '_XY_init'],'-dpdf','-r300')

% Change to X-Z view
az = 0;
el = 0;
view(az,el)
print([plotdir figtitle '_XZ_init'],'-dpdf','-r300')

% Change to Y-Z view
az = 90;
el = 0;
view(az,el)
print([plotdir figtitle '_YZ_init'],'-dpdf','-r300')


%% With initial conditions
% 
% % XY plane
% fig_initXY = figure
% qxy = quiver(X(1,:),Y(1,:),VX0,VY0, ...
%     'Color','b', ...
%     'AutoScale','off');
% grid on
% 
% % Add labels and heading
% title(titlestring,'Interpreter','latex')
% xlabel('$x$','Interpreter','latex')
% ylabel('$y$','Interpreter','latex')
% zlabel('$z$','Interpreter','latex')
% 
% % XZ plane
% fig_initXZ = figure
% qxz = quiver(X(1,:),Z(1,:),VX0,VZ0, ...
%     'Color','b', ...
%     'AutoScale','off');
% grid on
% 
% % Add labels and heading
% title(titlestring,'Interpreter','latex')
% xlabel('$x$','Interpreter','latex')
% ylabel('$y$','Interpreter','latex')
% zlabel('$z$','Interpreter','latex')
% 
% % XZ plane
% fig_initYZ = figure
% qyz = quiver(Y(1,:),Z(1,:),VY0,VZ0, ...
%     'Color','k', ...
%     'AutoScale','off');
% grid on
% 
% % Add labels and heading
% title(titlestring,'Interpreter','latex')
% xlabel('$x$','Interpreter','latex')
% ylabel('$y$','Interpreter','latex')
% zlabel('$z$','Interpreter','latex')
% 
% % XYZ 3D
% fig_init3D = figure
% q3d = quiver3(X(1,:),Y(1,:),Z(1,:),VX0,VY0,VZ0, ...
%     'Color','k', ...
%     'AutoScale','off', ...
%     'MaxHeadSize', 0.01);
% grid on
% 
% % Add labels and heading
% title(titlestring,'Interpreter','latex')
% xlabel('$x$','Interpreter','latex')
% ylabel('$y$','Interpreter','latex')
% zlabel('$z$','Interpreter','latex')
% 
% %% Quiver3 fix
% 
% headWidth = 8;
% headLength = 8;
% %     LineLength = 0.08;
% 
% %get the data from regular quiver
% Uq = q3d.UData;
% Vq = q3d.VData;
% Wq = q3d.WData;
% Xq = q3d.XData;
% Yq = q3d.YData;
% Zq = q3d.ZData;
% 
% %right version (with annotation)
% fig_init2D_fix = figure
% hold on
% for ii = 1:length(Xq)
%     headWidth = 5;
%     ah = annotation('arrow', ...
%         'headStyle','cback1', ...
%         'HeadLength',headLength, ...
%         'HeadWidth',headWidth);
%     set(ah,'parent',gca);
%     set(ah,'position', [Xq(ii) Zq(ii) Uq(ii) Wq(ii)]);
% end
% axis([-1 1 -1 1])
% grid on
% 
% % Add labels and heading
% title('Title','Interpreter','latex')
% xlabel('$x$','Interpreter','latex')
% ylabel('$y$','Interpreter','latex')
% zlabel('$z$','Interpreter','latex')

%% Save 3D interactive plot

% Get figure
% figure(fig)

% Set to default 3D view (az = -37.5, el = 30)
% view(3)

% Set equal axes
% sq = 2*r0;
% xticks((-sq:sq))
% yticks((-sq:sq))
% zticks((-sq:sq))
% axis([-sq sq -sq sq -sq sq])

% Save 3D interactive pdf
% fig2pdf3d(gca, [figtitle '_3D_tf' tf_s '_r' num2str(r0) '_interactive'])

