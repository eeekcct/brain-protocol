"""Map declarative control values to independent clip samples and display masks."""
from decimal import Decimal

from reproduction import keyed, require


def check_controls(data, gltf, reachable):
    clips = keyed(data.get('animations', []), 'id')
    controls = keyed(data.get('controls', []), 'id')
    occupied = set()
    for control in controls.values():
        low, high = control['min'], control['max']
        require(low < high and low <= control['default'] <= high, 'invalid control range or default')
        require(control['start'] < control['end'], 'invalid control interval')
        clip = clips.get(control['animation'])
        require(clip is not None, 'unknown control animation')
        animation = gltf['animations'][clip['index']]
        channels = animation.get('channels')
        require(isinstance(channels, list) and channels, 'missing control channels')
        for channel in channels:
            target = channel.get('target') if isinstance(channel, dict) else None
            require(isinstance(target, dict) and type(target.get('node')) is int
                    and target['node'] in reachable
                    and target.get('path') in ('rotation', 'translation', 'scale', 'weights'),
                    'invalid or unreachable control target')
            address = (target['node'], target['path'])
            require(address not in occupied, 'conflicting control channels')
            occupied.add(address)
    return controls


def control_samples(controls, values):
    """Use the default of each omitted control. No script or automatic playback."""
    require(values.keys() <= controls.keys(), 'unknown control')
    samples = {}
    for key, control in controls.items():
        value = values.get(key, control['default'])
        low, high = control['min'], control['max']
        require(low <= value <= high, 'control value out of range')
        start, end = Decimal(control['start']), Decimal(control['end'])
        fraction = (Decimal(value) - Decimal(low)) / (Decimal(high) - Decimal(low))
        samples[control['animation']] = start + fraction * (end - start)
    return samples


def hidden_nodes(mapping, visibility):
    """Return stable node IDs hidden by any disabled group in a validated map."""
    groups = keyed(mapping.get('groups', []), 'id')
    require(visibility.keys() <= groups.keys(), 'unknown visibility group')
    pending = [part for key, group in groups.items()
               if not visibility.get(key, group.get('visible', True)) for part in group['parts']]
    parts = keyed(mapping['parts'], 'id')
    children = {}
    for key, part in parts.items():
        children.setdefault(part.get('parent'), []).append(key)
    visited, hidden = set(), set()
    while pending:
        key = pending.pop()
        if key not in visited:
            visited.add(key)
            hidden.update(parts[key].get('nodes', []))
            pending.extend(children.get(key, []))
    return hidden
