%% Script for generating illustrative plot of r = log_e(rbar)
% Author: Robin T. Bye
% Last updated: 21 March 2018
%
% Plot of logarithmically spaced horizontal lines and equally spaced vertical
% lines in a theta-r diagram.

close all, clear variables, clc

%% Horizontal lines (log-spaced)
rsmax = 20;
rs = 1:2:rsmax;
logrs = log(rs);
xs = [-rsmax*1.1,rsmax*1.1];
ys = [logrs(1),logrs(1)];
fig = figure;
hold on
for k=2:length(rs)
    ys(:) = logrs(k);
    plot(xs,ys,'k')
end

%% Vertical lines (equally spaced)
ymax = max(ys);
xs = -rsmax:4:rsmax;
for k=1:length(xs)
    plot([xs(k),xs(k)],[0,ymax*1.05],'k')
end

%% Plot axes
plot([0 0],[0 ymax*1.1],'k','LineWidth',1')
plot([-rsmax*1.1 rsmax*1.1],[0 0],'k','LineWidth',1')

%% Save figure with ticks and box
saveas(fig,'figure9bloglinesTicks.jpg')

%% Remove ticks and box and save figure
set(gca,'box','off','color','none','xtick',[],'ytick',[],'Visible','off')
fig.PaperPositionMode = 'auto';
fig_pos = fig.PaperPosition;
fig.PaperSize = [fig_pos(3) fig_pos(4)];
print(fig,'figure9bloglines.ps','-bestfit')
print(fig,'figure9bloglines.jpg','-bestfit')