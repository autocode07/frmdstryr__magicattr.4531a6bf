"""
Copyright (c) 2018, Jairus Martin.

Distributed under the terms of the MIT License.

The full license is in the file LICENSE, distributed with this software.

Created on June, 2018
"""
import ast
import sys
from functools import reduce


#: Types of AST nodes that are used
_AST_TYPES = (ast.Name, ast.Attribute, ast.Subscript, ast.Call)
_STRING_TYPE = basestring if sys.version_info.major == 2 else str


def get(obj, attr, **kwargs):
    """ A getattr that supports nested lookups on objects, dicts, lists, and
    any combination in between.
    
    Parameters
    ---------
    obj: Object
        An object to lookup the attribute on
    attr: String
        A attribute string to lookup
    kwargs:
        default: Any
            A default value used as a fallback if attr doesn't exist

    Returns
    -------
    result: Object
        The object retrieved or the default fallback value, if it was passed
    """
    for chunk in _parse(attr):
        try:
            obj = _lookup(obj, chunk)
        except Exception as ex:
            if "default" in kwargs:
                return kwargs["default"]
            else:
                raise ex
    return obj


def set(obj, attr, val):
    """ A setattr that supports nested lookups on objects, dicts, lists, and
    any combination in between.
    
    Parameters
    ---------
    obj: Object
        An object to lookup the attribute on
    attr: String
        A attribute string to lookup
    val: Object
        The value to set
        
    """
    obj, attr_or_key, is_subscript = lookup(obj, attr)
    if is_subscript:
        obj[attr_or_key] = val
    else:
        setattr(obj, attr_or_key, val)


def delete(obj, attr):
    """ A delattr that supports deletion of a nested lookups on objects, 
    dicts, lists, and any combination in between.
    
    Parameters
    ---------
    obj: Object
        An object to lookup the attribute on
    attr: String
        A attribute string to lookup
    """
    obj, attr_or_key, is_subscript = lookup(obj, attr)
    if is_subscript:
        del obj[attr_or_key]
    else:
        delattr(obj, attr_or_key)


def _parse(attr):
    """ Parse and validate an attr string 
    
    Parameters
    ----------
    attr: String
    
    Returns
    -------
    nodes: List
        List of ast nodes
    
    """
    if not isinstance(attr, _STRING_TYPE):
        raise TypeError("Attribute must be a string")
    
    try:
        # Parse the attribute string as a Python expression
        tree = ast.parse(attr, mode='eval')
        expr = tree.body
        
        # Convert the expression into a list of nodes representing the lookup path
        nodes = []
        
        def extract_nodes(node):
            if isinstance(node, ast.Name):
                nodes.append(node)
            elif isinstance(node, ast.Attribute):
                extract_nodes(node.value)
                nodes.append(node)
            elif isinstance(node, ast.Subscript):
                extract_nodes(node.value)
                nodes.append(node)
            elif isinstance(node, ast.Call):
                raise ValueError("Function calls are not allowed in attribute lookups")
            else:
                raise ValueError("Unsupported node type: %s" % type(node).__name__)
        
        extract_nodes(expr)
        
        # Validate all nodes are of supported types
        for node in nodes:
            if not isinstance(node, _AST_TYPES):
                raise ValueError("Unsupported node type: %s" % type(node).__name__)
        
        return nodes
        
    except SyntaxError as e:
        raise ValueError("Invalid attribute syntax: %s" % attr)


def _parse(attr):
    """ Parse and validate an attr string 
    
    Parameters
    ----------
    attr: String
    
    Returns
    -------
    nodes: List
        List of ast nodes
    
    """
    if not isinstance(attr, _STRING_TYPE):
        raise TypeError("Attribute name must be a string")
    nodes = ast.parse(attr).body
    if not nodes or not isinstance(nodes[0], ast.Expr):
        raise ValueError("Invalid expression: %s"%attr)
    return reversed([n for n in ast.walk(nodes[0])
                     if isinstance(n, _AST_TYPES)])


def _lookup_subscript_value(node):
    """ Lookup the value of ast node on the object.
    
    Parameters
    ---------
    obj: Object
        An object to lookup the attribute, index, or key
    node: ast.Attribute, ast.Name, or ast.Subscript
        Node to lookup
        
    Returns
    -------
    result: Object
        The object retrieved
    """
    # Handle indexes
    if isinstance(node, ast.Num):
        return node.n
    # Handle string keys
    elif isinstance(node, ast.Str):
        return node.s
    # Handle negative indexes
    elif (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
          and isinstance(node.operand, ast.Num)):
        return -node.operand.n
    raise NotImplementedError("Subscript node is not supported: "
                              "%s" % ast.dump(node))


def _lookup(obj, node):
    """ Lookup the given ast node on the object.
    
    Parameters
    ---------
    obj: Object
        An object to lookup the attribute, index, or key
    node: ast.Attribute, ast.Name, or ast.Subscript
        Node to lookup
        
    Returns
    -------
    result: Object
        The object retrieved
    """
    if isinstance(node, ast.Attribute):
        return getattr(obj, node.attr)
    elif isinstance(node, ast.Subscript):
        return obj[_lookup_subscript_value(node.slice.value)]
    elif isinstance(node, ast.Name):
        return getattr(obj, node.id)
    elif isinstance(node, ast.Call):
        raise ValueError("Function calls are not allowed.")
    raise NotImplementedError("Node is not supported: %s" % node)
