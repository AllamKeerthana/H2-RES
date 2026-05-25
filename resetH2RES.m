function simIn = resetH2RES(simIn)
% Reset function for H2-RES RL environment

% ---- Initial states ----
SOC_init  = 0.5;
SOCH_init = 0.5;

% ---- Set model variables ----
simIn = setVariable(simIn, 'SOC_init',  SOC_init);
simIn = setVariable(simIn, 'SOCH_init', SOCH_init);

end
