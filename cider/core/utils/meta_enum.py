from enum import EnumMeta


class MetaEnum(EnumMeta):
    def __contains__(cls, item):
        return item in cls._value2member_map_
