from enum import Enum
import copy

class Variable:
        class _Type(Enum):
                VARIABLE = 'variable'
                LIBRARY = 'library'
                EQUATION = 'equation'
                TEMPERATURE = 'temperature'

        def __init__(self, name: str, type: str = 'variable') -> None:
                self._name = name
                self._type = self._Type(type).value
                self._value = ''

        def get_name(self) -> str:
                return self._name
        
        def get_value(self) -> int | float | str | list:
                return self._value
        
        def get_value_definition(self) -> str:                     
                if self._type == self._Type.EQUATION.value:
                        return f".param {self._name}='{self._value}'"

                if self._type == self._Type.LIBRARY.value:
                        return f'.lib {self._name} {self._value}'

                if self._type == self._Type.TEMPERATURE.value:
                        return f'.temp {self._value}'

                return f'.param {self._name}={self._value}'
        
        def set_value(self, value: int | float | str | list) -> None:
                if isinstance(value, list) and not value:
                        raise ValueError(f"Spiceybun: no values given for {self._name}.")

                self._value = value

        def get_split(self) -> list:
                value = self.get_value()

                if not isinstance(value, list):
                        return [self]

                return_list = []

                for variable in value:
                        object_copy = copy.deepcopy(self)

                        object_copy.set_value(variable)
                        return_list.append(object_copy)

                return return_list
        
        def get_dict(self) -> dict:
                return {
                        "name": self._name,
                        "value": self._value,
                }