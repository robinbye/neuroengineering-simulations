%% Script for generating illustrative plot of r = log_e(rbar)
% Author: Robin T. Bye
% Last updated: 15 January 2018
%
% It turns out too hard to "hack" Matlab into making a nice illustration.
% Instead, the following script plots r = log_e(rbar) and removes all axes,
% numbers, background colour, etc., and saves the images as a vector image in
% eps. 
% The eps file can be imported in a vector graphics editor such as Inkscape,
% where arrows for the x and y axes etc. can be added.
% The file produced by Inkscape will be scalable with loss of quality.

close all, clear variables, clc
rbarmax = 8;
rbar = 0.1:0.01:rbarmax;
r = log(rbar);
fig = figure;
plot(rbar,r,'k','LineWidth',1)
hold on
plot(1,0,'k.','MarkerFaceColor','k')
axis equal
set(gca,'box','off','color','none','xtick',[],'ytick',[],'Visible','off')
saveas(fig,'loge_rbar.eps')

