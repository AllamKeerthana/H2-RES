%% ============================================================
%  DQN Agent for H2-RES RL Scheduling (Discrete actions)
%  MATLAB R2025b Compatible (Corrected)
% ============================================================



%% 1) Observation Spec
% Observation = [P_WT_norm, P_PV_norm, Load_norm, SOC, SOCH]
obsInfo = rlNumericSpec([5 1], ...
    'LowerLimit', [0;0;0;0;0], ...
    'UpperLimit', [1;1;1;1;1]);   % since we normalize powers 0..1

obsInfo.Name = "observation";

%% 2) Action Spec (Discrete 27 actions)
actInfo = rlFiniteSetSpec(1:27);
actInfo.Name = "actionIndex";

%% 3) Q-Network (Outputs 27 Q-values)
qLayers = [
    featureInputLayer(5, "Name","observation")

    fullyConnectedLayer(128,"Name","fc1")
    reluLayer("Name","relu1")

    fullyConnectedLayer(128,"Name","fc2")
    reluLayer("Name","relu2")

    fullyConnectedLayer(27,"Name","QValues")
];

qNet = layerGraph(qLayers);

critic = rlVectorQValueFunction(qNet, obsInfo, actInfo, ...
    "ObservationInputNames","observation");

%% 4) DQN Agent Options
agentOpts = rlDQNAgentOptions( ...
    "UseDoubleDQN", true, ...
    "TargetUpdateFrequency", 4, ...
    "ExperienceBufferLength", 1e5, ...
    "MiniBatchSize", 64, ...
    "DiscountFactor", 0.995);

% Exploration (epsilon-greedy) - corrected for 27 actions
agentOpts.EpsilonGreedyExploration.Epsilon     = 1.0;
agentOpts.EpsilonGreedyExploration.EpsilonDecay= 5e-5;   % slower decay
agentOpts.EpsilonGreedyExploration.EpsilonMin  = 0.2;    % higher min exploration

%% 5) Create DQN Agent
agentObj = rlDQNAgent(critic, agentOpts);

disp("✅ DQN agent created successfully (corrected)");
