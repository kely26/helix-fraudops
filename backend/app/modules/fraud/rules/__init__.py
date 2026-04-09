from app.modules.fraud.interfaces import BaseFraudRule
from app.modules.fraud.rules.custom_threshold import CustomThresholdDatabaseRule
from app.modules.fraud.rules.first_time_high_value_transfer import FirstTimeHighValueTransferRule
from app.modules.fraud.rules.impossible_travel import ImpossibleTravelRule
from app.modules.fraud.rules.new_device_high_risk import NewDeviceHighRiskTransactionRule
from app.modules.fraud.rules.rapid_repeated_transfers import RapidRepeatedTransfersRule
from app.modules.fraud.rules.risky_destination_concentration import RiskyDestinationConcentrationRule
from app.modules.fraud.rules.round_number_pattern import RoundNumberSuspiciousPatternRule
from app.modules.fraud.rules.sim_swap_signal import SimSwapRiskSignalRule
from app.modules.fraud.rules.unusual_transaction_spike import UnusualTransactionAmountSpikeRule
from app.modules.fraud.rules.wallet_fan_out import WalletFanOutBehaviorRule


def get_builtin_rules() -> list[BaseFraudRule]:
    return [
        RapidRepeatedTransfersRule(),
        UnusualTransactionAmountSpikeRule(),
        FirstTimeHighValueTransferRule(),
        NewDeviceHighRiskTransactionRule(),
        WalletFanOutBehaviorRule(),
        RoundNumberSuspiciousPatternRule(),
        ImpossibleTravelRule(),
        RiskyDestinationConcentrationRule(),
        SimSwapRiskSignalRule(),
    ]


__all__ = [
    "CustomThresholdDatabaseRule",
    "get_builtin_rules",
]
